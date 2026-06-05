-- Backfill scheduling messages for semi-finished inventory that was already inbounded.
-- Also expands sys_notice.remark because message metadata carries route and recipient data.

ALTER TABLE public.sys_notice
    ALTER COLUMN remark TYPE text;

WITH planner_recipients AS (
    SELECT array_agg(DISTINCT u.user_id ORDER BY u.user_id) AS recipient_ids
      FROM public.sys_user u
      JOIN public.sys_user_role ur ON ur.user_id = u.user_id
      JOIN public.sys_role r ON r.role_id = ur.role_id
      LEFT JOIN public.sys_role_menu rm ON rm.role_id = r.role_id
      LEFT JOIN public.sys_menu m ON m.menu_id = rm.menu_id
     WHERE u.status = '0'
       AND u.del_flag = '0'
       AND r.status = '0'
       AND r.del_flag = '0'
       AND (
            r.role_key IN ('entrust_production_user', 'production_planner', 'planner', 'scheduling_planner')
            OR r.role_name LIKE U&'%\6392\4ea7%'
            OR m.perms = 'scheduling:order:list'
       )
),
candidate_inventory AS (
    SELECT
        pi.*,
        COALESCE(
            substring(COALESCE(pi.source_order_no, pi.source_no, '') FROM '(WO[A-Za-z0-9_-]*)'),
            NULLIF(pi.source_order_no, ''),
            NULLIF(pi.source_no, ''),
            pi.inventory_no
        ) AS scheduling_order_no
      FROM public.part_inventory pi
     WHERE pi.inventory_type = 'semi_finished'
       AND pi.source_type = 'outsource_inbound'
       AND COALESCE(pi.inventory_status, '') = 'available'
       AND COALESCE(pi.quantity, 0) > 0
       AND NOT EXISTS (
            SELECT 1
              FROM public.sys_notice n
             WHERE n.remark LIKE '%"bt":"semi_finished_inbound_waiting_schedule"%'
               AND n.remark LIKE '%"bi":' || pi.id::text || '%'
       )
)
INSERT INTO public.sys_notice (
    notice_title,
    notice_type,
    notice_content,
    status,
    create_by,
    create_time,
    update_by,
    update_time,
    remark
)
SELECT
    LEFT(U&'\534a\6210\54c1\5df2\5165\5e93\ff0c\7b49\5f85\6392\4ea7-' || COALESCE(ci.source_no, ci.inventory_no), 50),
    '1',
    convert_to(
        U&'\534a\6210\54c1\5df2\5165\5e93\ff0c\7b49\5f85\6392\4ea7\3002\5165\5e93\5355 '
        || COALESCE(ci.source_no, '-')
        || U&'\ff0c\6a21\5177 '
        || COALESCE(ci.mold_no, '-')
        || U&'\ff0c\96f6\4ef6 '
        || COALESCE(ci.part_no, '-')
        || U&'\ff0c\5df2\5b8c\6210\5de5\5e8f '
        || COALESCE(ci.completed_operation_text, '-')
        || U&'\ff0c\5165\5e93 '
        || COALESCE(ci.quantity::text, '0')
        || ' '
        || COALESCE(ci.unit, U&'\4ef6')
        || U&'\3002',
        'UTF8'
    ),
    '0',
    'system',
    COALESCE(ci.created_at, now()),
    'system',
    now(),
    '[MSG_META]' || jsonb_build_object(
        'm', U&'\6392\4ea7\7ba1\7406',
        'bt', 'semi_finished_inbound_waiting_schedule',
        'bi', ci.id,
        'bn', ci.scheduling_order_no,
        'op', 'semi_finished_inbound',
        'ol', U&'\534a\6210\54c1\5165\5e93',
        'st', 'waiting_schedule',
        'sl', U&'\7b49\5f85\6392\4ea7',
        'mt', 'business',
        'ac', 'run_order_aps',
        'rp', '/scheduling/planning/order',
        'rq', jsonb_build_object(
            'from', 'semiFinishedInbound',
            'order', ci.scheduling_order_no,
            'mold', COALESCE(ci.mold_no, ''),
            'part', COALESCE(ci.part_no, ''),
            'autoRun', '1',
            'inventoryId', ci.id::text,
            'inboundNo', COALESCE(ci.source_no, '')
        ),
        'ru', pr.recipient_ids
    )::text
  FROM candidate_inventory ci
 CROSS JOIN planner_recipients pr
 WHERE pr.recipient_ids IS NOT NULL
   AND array_length(pr.recipient_ids, 1) > 0;
