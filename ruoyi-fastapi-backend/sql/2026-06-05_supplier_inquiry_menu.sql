DO $$
DECLARE
    v_menu_id bigint;
    v_supplier_role_id bigint;
BEGIN
    SELECT menu_id
      INTO v_menu_id
      FROM public.sys_menu
     WHERE parent_id = 4000
       AND path = 'supplierInquiry'
       AND menu_type = 'C'
     LIMIT 1;

    IF v_menu_id IS NULL THEN
        SELECT GREATEST(COALESCE(MAX(menu_id), 0), 9800) + 1
          INTO v_menu_id
          FROM public.sys_menu;

        INSERT INTO public.sys_menu (
            menu_id, menu_name, parent_id, order_num, path, component, query,
            route_name, is_frame, is_cache, menu_type, visible, status,
            perms, icon, create_by, create_time, update_by, update_time, remark
        )
        VALUES (
            v_menu_id, '供应商询价', 4000, 7, 'supplierInquiry',
            'entrust/quotation/index', '', 'SupplierInquiry',
            1, 0, 'C', '0', '0', 'entrust:quotation:list',
            'form', 'admin', now(), '', NULL, '供应商查看询价并填写报价'
        );
    ELSE
        UPDATE public.sys_menu
           SET menu_name = '供应商询价',
               parent_id = 4000,
               order_num = 7,
               path = 'supplierInquiry',
               component = 'entrust/quotation/index',
               route_name = 'SupplierInquiry',
               is_frame = 1,
               is_cache = 0,
               menu_type = 'C',
               visible = '0',
               status = '0',
               perms = 'entrust:quotation:list',
               icon = 'form',
               update_by = 'admin',
               update_time = now(),
               remark = '供应商查看询价并填写报价'
         WHERE menu_id = v_menu_id;
    END IF;

    SELECT role_id
      INTO v_supplier_role_id
      FROM public.sys_role
     WHERE role_key = 'supplier'
     LIMIT 1;

    IF v_supplier_role_id IS NOT NULL THEN
        INSERT INTO public.sys_role_menu(role_id, menu_id)
        VALUES
            (v_supplier_role_id, v_menu_id),
            (v_supplier_role_id, 9446),
            (v_supplier_role_id, 9447),
            (v_supplier_role_id, 9448),
            (v_supplier_role_id, 9449)
        ON CONFLICT DO NOTHING;
    END IF;

    PERFORM setval(
        'public.sys_menu_menu_id_seq',
        GREATEST(
            (SELECT COALESCE(MAX(menu_id), 1) FROM public.sys_menu),
            (SELECT last_value FROM public.sys_menu_menu_id_seq)
        ),
        true
    );
END $$;
