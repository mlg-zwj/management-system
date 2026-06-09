CREATE TABLE IF NOT EXISTS public.supplier_process_confirm (
    id BIGSERIAL PRIMARY KEY,
    confirm_no VARCHAR(64) NOT NULL UNIQUE,
    source_type VARCHAR(32) NOT NULL,
    source_id BIGINT NOT NULL,
    source_no VARCHAR(64),
    operation_type VARCHAR(32) NOT NULL,
    supplier_id BIGINT NOT NULL,
    supplier_name VARCHAR(128),
    confirm_status VARCHAR(32) NOT NULL DEFAULT 'pending',
    processed_result VARCHAR(32),
    request_reason VARCHAR(500),
    supplier_remark VARCHAR(500),
    request_by BIGINT,
    request_by_name VARCHAR(100),
    request_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    confirm_by BIGINT,
    confirm_by_name VARCHAR(100),
    confirm_time TIMESTAMP,
    create_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    update_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    is_deleted SMALLINT DEFAULT 0
);

COMMENT ON TABLE public.supplier_process_confirm IS '供应商加工状态确认表';
COMMENT ON COLUMN public.supplier_process_confirm.confirm_no IS '确认单号';
COMMENT ON COLUMN public.supplier_process_confirm.source_type IS '来源类型：purchase_order/outsourcing_order';
COMMENT ON COLUMN public.supplier_process_confirm.source_id IS '来源单据 ID';
COMMENT ON COLUMN public.supplier_process_confirm.operation_type IS '操作类型：cancel/return/change_supplier';
COMMENT ON COLUMN public.supplier_process_confirm.confirm_status IS '确认状态：pending/confirmed';
COMMENT ON COLUMN public.supplier_process_confirm.processed_result IS '加工结果：processed/not_processed';

CREATE INDEX IF NOT EXISTS idx_spc_source
    ON public.supplier_process_confirm (source_type, source_id);

CREATE INDEX IF NOT EXISTS idx_spc_supplier_status
    ON public.supplier_process_confirm (supplier_id, confirm_status);

CREATE INDEX IF NOT EXISTS idx_spc_operation
    ON public.supplier_process_confirm (operation_type);

CREATE UNIQUE INDEX IF NOT EXISTS uq_spc_pending_source_operation
    ON public.supplier_process_confirm (source_type, source_id, operation_type)
    WHERE confirm_status = 'pending' AND COALESCE(is_deleted, 0) = 0;

DO $$
DECLARE
    v_supplier_parent_id bigint;
    v_supplier_page_id bigint;
    v_purchase_order_menu_id bigint;
    v_outsource_order_menu_id bigint;
BEGIN
    SELECT menu_id
      INTO v_supplier_parent_id
      FROM public.sys_menu
     WHERE parent_id = 0
       AND (path = 'supplier' OR menu_name IN ('供应商门户', '供应商'))
     ORDER BY menu_id
     LIMIT 1;

    IF v_supplier_parent_id IS NULL THEN
        v_supplier_parent_id := 4000;
    END IF;

    SELECT menu_id
      INTO v_supplier_page_id
      FROM public.sys_menu
     WHERE perms = 'supplier:processConfirm:list'
     LIMIT 1;

    IF v_supplier_page_id IS NULL THEN
        SELECT GREATEST(COALESCE(MAX(menu_id), 0), 9900) + 1
          INTO v_supplier_page_id
          FROM public.sys_menu;

        INSERT INTO public.sys_menu (
            menu_id, menu_name, parent_id, order_num, path, component, query,
            route_name, is_frame, is_cache, menu_type, visible, status,
            perms, icon, create_by, create_time, update_by, update_time, remark
        )
        VALUES (
            v_supplier_page_id, '加工状态确认', v_supplier_parent_id, 9, 'processConfirm',
            'supplier/processConfirm/index', '', 'SupplierProcessConfirm',
            1, 0, 'C', '0', '0', 'supplier:processConfirm:list',
            'form', 'admin', now(), '', NULL, '供应商确认采购/委外是否已加工'
        );
    ELSE
        UPDATE public.sys_menu
           SET menu_name = '加工状态确认',
               parent_id = v_supplier_parent_id,
               order_num = 9,
               path = 'processConfirm',
               component = 'supplier/processConfirm/index',
               route_name = 'SupplierProcessConfirm',
               menu_type = 'C',
               visible = '0',
               status = '0',
               update_by = 'admin',
               update_time = now(),
               remark = '供应商确认采购/委外是否已加工'
         WHERE menu_id = v_supplier_page_id;
    END IF;

    INSERT INTO public.sys_menu (
        menu_id, menu_name, parent_id, order_num, path, component, query,
        route_name, is_frame, is_cache, menu_type, visible, status,
        perms, icon, create_by, create_time, update_by, update_time, remark
    )
    SELECT nextval('public.sys_menu_menu_id_seq'), item.menu_name, v_supplier_page_id, item.order_num,
           '#', '', '', '', 1, 0, 'F', '0', '0', item.perms, '#',
           'admin', now(), '', NULL, item.remark
      FROM (
        VALUES
            ('加工状态确认提交', 1, 'supplier:processConfirm:confirm', '供应商提交已加工/未加工结果')
      ) AS item(menu_name, order_num, perms, remark)
     WHERE NOT EXISTS (
        SELECT 1 FROM public.sys_menu existing WHERE existing.perms = item.perms
     );

    SELECT menu_id
      INTO v_purchase_order_menu_id
      FROM public.sys_menu
     WHERE perms = 'purchase:order:list'
     ORDER BY menu_id
     LIMIT 1;

    IF v_purchase_order_menu_id IS NOT NULL THEN
        INSERT INTO public.sys_menu (
            menu_id, menu_name, parent_id, order_num, path, component, query,
            route_name, is_frame, is_cache, menu_type, visible, status,
            perms, icon, create_by, create_time, update_by, update_time, remark
        )
        SELECT nextval('public.sys_menu_menu_id_seq'), item.menu_name, v_purchase_order_menu_id, item.order_num,
               '#', '', '', '', 1, 0, 'F', '0', '0', item.perms, '#',
               'admin', now(), '', NULL, item.remark
          FROM (
            VALUES
                ('采购供应商确认查询', 30, 'supplierProcessConfirm:list', '内部查询供应商加工确认任务'),
                ('采购供应商确认发起', 31, 'supplierProcessConfirm:create', '内部发起供应商加工确认任务'),
                ('采购确认后撤单', 32, 'supplierProcessConfirm:cancel', '供应商确认后执行撤单')
          ) AS item(menu_name, order_num, perms, remark)
         WHERE NOT EXISTS (
            SELECT 1 FROM public.sys_menu existing WHERE existing.perms = item.perms
         );

        INSERT INTO public.sys_role_menu(role_id, menu_id)
        SELECT rm.role_id, m.menu_id
          FROM public.sys_role_menu rm
          JOIN public.sys_menu m ON m.perms IN (
              'supplierProcessConfirm:list',
              'supplierProcessConfirm:create',
              'supplierProcessConfirm:cancel'
          )
         WHERE rm.menu_id = v_purchase_order_menu_id
        ON CONFLICT DO NOTHING;
    END IF;

    SELECT menu_id
      INTO v_outsource_order_menu_id
      FROM public.sys_menu
     WHERE perms = 'system:outsourceOrder:list'
     ORDER BY menu_id
     LIMIT 1;

    IF v_outsource_order_menu_id IS NOT NULL THEN
        INSERT INTO public.sys_role_menu(role_id, menu_id)
        SELECT rm.role_id, m.menu_id
          FROM public.sys_role_menu rm
          JOIN public.sys_menu m ON m.perms IN (
              'supplierProcessConfirm:list',
              'supplierProcessConfirm:create',
              'supplierProcessConfirm:cancel'
          )
         WHERE rm.menu_id = v_outsource_order_menu_id
        ON CONFLICT DO NOTHING;
    END IF;

    INSERT INTO public.sys_role_menu(role_id, menu_id)
    SELECT rm.role_id, child.menu_id
      FROM public.sys_role_menu rm
      JOIN public.sys_menu page_menu ON page_menu.menu_id = rm.menu_id
      JOIN public.sys_menu child ON child.perms IN ('supplier:processConfirm:list', 'supplier:processConfirm:confirm')
     WHERE page_menu.perms IN ('supplier:purchaseOrder:list', 'supplier:delivery:list', 'entrust:quotation:list')
    ON CONFLICT DO NOTHING;

    INSERT INTO public.sys_role_menu(role_id, menu_id)
    SELECT rm.role_id, child.menu_id
      FROM public.sys_role_menu rm
      JOIN public.sys_menu page_menu ON page_menu.menu_id = rm.menu_id
      JOIN public.sys_menu child ON child.perms = 'supplier:processConfirm:confirm'
     WHERE page_menu.perms = 'supplier:purchaseOrder:list'
    ON CONFLICT DO NOTHING;
END $$;
