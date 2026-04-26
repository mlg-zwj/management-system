BEGIN;

-- 第5版阶段一：采购数据生命周期收口
-- 目的：
-- 1. 清理草稿采购申请被删除后残留的候选供应商/决策历史孤儿数据
-- 2. 清理采购订单被删除后残留的发货/直送/入库关联孤儿数据
-- 3. 为后续“删除边界 + 取消/作废策略”落地前，先把历史脏数据收口

-- 0. 可选：执行前先查看当前孤儿数据数量
-- select count(*) as candidate_orphans
-- from purchase_request_supplier_candidate c
-- left join purchase_request_detail d on d.id = c.request_detail_id
-- where d.id is null;
--
-- select count(*) as decision_orphans
-- from purchase_request_supplier_decision c
-- left join purchase_request_detail d on d.id = c.request_detail_id
-- where d.id is null;
--
-- select count(*) as delivery_orphans
-- from purchase_supplier_delivery d
-- left join purchase_order o on o.id = d.purchase_order_id
-- where d.purchase_order_id is not null and o.id is null;


-- 1. 先清理供应商决策阶段孤儿数据
DELETE FROM purchase_request_supplier_candidate c
WHERE NOT EXISTS (
    SELECT 1
    FROM purchase_request_detail d
    WHERE d.id = c.request_detail_id
);

DELETE FROM purchase_request_supplier_decision d
WHERE NOT EXISTS (
    SELECT 1
    FROM purchase_request_detail prd
    WHERE prd.id = d.request_detail_id
);


-- 2. 清理直送确认日志孤儿数据
DELETE FROM purchase_direct_delivery_confirm c
WHERE NOT EXISTS (
    SELECT 1
    FROM purchase_direct_delivery d
    WHERE d.id = c.direct_delivery_id
);


-- 3. 清理供应商发货异常孤儿数据
DELETE FROM purchase_supplier_delivery_exception e
WHERE NOT EXISTS (
    SELECT 1
    FROM purchase_supplier_delivery d
    WHERE d.id = e.delivery_id
)
OR NOT EXISTS (
    SELECT 1
    FROM purchase_supplier_delivery_detail dd
    WHERE dd.id = e.delivery_detail_id
);


-- 4. 清理供应商发货明细孤儿数据
DELETE FROM purchase_supplier_delivery_detail dd
WHERE NOT EXISTS (
    SELECT 1
    FROM purchase_supplier_delivery d
    WHERE d.id = dd.delivery_id
)
OR NOT EXISTS (
    SELECT 1
    FROM purchase_order_detail od
    WHERE od.id = dd.purchase_order_detail_id
);


-- 5. 清理供应商发货单孤儿数据
DELETE FROM purchase_supplier_delivery d
WHERE (d.purchase_order_id IS NOT NULL AND NOT EXISTS (
        SELECT 1
        FROM purchase_order o
        WHERE o.id = d.purchase_order_id
    ))
   OR NOT EXISTS (
        SELECT 1
        FROM purchase_supplier_delivery_detail dd
        WHERE dd.delivery_id = d.id
    );


-- 6. 清理直送委外孤儿数据
DELETE FROM purchase_direct_delivery d
WHERE NOT EXISTS (
    SELECT 1
    FROM purchase_order_detail od
    WHERE od.id = d.purchase_order_detail_id
)
OR (d.purchase_order_id IS NOT NULL AND NOT EXISTS (
        SELECT 1
        FROM purchase_order o
        WHERE o.id = d.purchase_order_id
    ));


-- 7. 清理入库明细孤儿数据
DELETE FROM material_inbound_detail d
WHERE NOT EXISTS (
    SELECT 1
    FROM material_inbound i
    WHERE i.id = d.inbound_id
)
OR (d.order_detail_id IS NOT NULL AND NOT EXISTS (
        SELECT 1
        FROM purchase_order_detail od
        WHERE od.id = d.order_detail_id
    ))
OR (d.supplier_delivery_id IS NOT NULL AND NOT EXISTS (
        SELECT 1
        FROM purchase_supplier_delivery psd
        WHERE psd.id = d.supplier_delivery_id
    ))
OR (d.supplier_delivery_detail_id IS NOT NULL AND NOT EXISTS (
        SELECT 1
        FROM purchase_supplier_delivery_detail psdd
        WHERE psdd.id = d.supplier_delivery_detail_id
    ));


-- 8. 清理没有明细的孤儿入库单
DELETE FROM material_inbound i
WHERE NOT EXISTS (
    SELECT 1
    FROM material_inbound_detail d
    WHERE d.inbound_id = i.id
);

COMMIT;
