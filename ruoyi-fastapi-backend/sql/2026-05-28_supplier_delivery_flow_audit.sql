-- Supplier delivery flow audit.
-- Purpose:
-- 1. Find supplier delivery details that are actually direct-to-outsource by purchase order mode.
-- 2. Find direct-to-outsource records that have been occupied by normal inbound.
-- 3. Summarize factory delivery/inbound and outsource delivery/confirmation by purchase order detail.
-- 4. Compare purchase order header tracking values with detail summaries.

-- 1. Supplier delivery details whose purchase order is direct-to-outsource.
select
    psd.id as delivery_id,
    psd.delivery_no,
    psdd.id as delivery_detail_id,
    psdd.purchase_order_id,
    psdd.purchase_order_no,
    psdd.purchase_order_detail_id,
    po.receive_mode as order_receive_mode,
    psdd.material_no,
    psdd.material_name,
    psdd.delivery_qty
from purchase_supplier_delivery psd
join purchase_supplier_delivery_detail psdd on psdd.delivery_id = psd.id
join purchase_order po on po.id = psdd.purchase_order_id
where coalesce(psd.is_deleted, 0) != 1
  and coalesce(po.is_deleted, 0) != 1
  and po.receive_mode = 'direct_to_outsource'
  and coalesce(psd.status, '') != 'cancelled'
order by psd.id, psdd.id;

-- 2. Direct-to-outsource records occupied by normal inbound.
select
    pdd.id as direct_delivery_id,
    pdd.delivery_no,
    pdd.purchase_order_id,
    pdd.purchase_order_no,
    pdd.purchase_order_detail_id,
    pdd.material_no,
    pdd.material_name,
    pdd.delivery_qty as direct_delivery_qty,
    coalesce(sum(mid.inbound_quantity), 0) as factory_inbound_qty
from purchase_direct_delivery pdd
left join material_inbound_detail mid on mid.order_detail_id = pdd.purchase_order_detail_id
left join material_inbound mi on mi.id = mid.inbound_id and coalesce(mi.is_deleted, 0) != 1
where coalesce(pdd.is_deleted, 0) != 1
  and coalesce(pdd.status, '') != 'cancelled'
group by
    pdd.id,
    pdd.delivery_no,
    pdd.purchase_order_id,
    pdd.purchase_order_no,
    pdd.purchase_order_detail_id,
    pdd.material_no,
    pdd.material_name,
    pdd.delivery_qty
having coalesce(sum(mid.inbound_quantity), 0) > 0
order by pdd.id;

-- 3. Flow summary by purchase order detail.
with supplier_delivery as (
    select
        psdd.purchase_order_detail_id,
        sum(
            case
                when coalesce(po.receive_mode, 'company_warehouse') = 'company_warehouse'
                    then coalesce(psdd.delivery_qty, 0) - coalesce(psdd.return_qty, 0)
                else 0
            end
        ) as factory_delivery_qty,
        sum(
            case
                when coalesce(po.receive_mode, 'company_warehouse') = 'direct_to_outsource'
                    then coalesce(psdd.delivery_qty, 0) - coalesce(psdd.return_qty, 0)
                else 0
            end
        ) as outsource_delivery_qty,
        sum(
            case
                when coalesce(po.receive_mode, 'company_warehouse') = 'company_warehouse'
                    then coalesce(psdd.received_qty, 0)
                else 0
            end
        ) as factory_received_qty
    from purchase_supplier_delivery_detail psdd
    join purchase_supplier_delivery psd on psd.id = psdd.delivery_id
    join purchase_order po on po.id = psdd.purchase_order_id
    where coalesce(psd.is_deleted, 0) != 1
      and coalesce(psd.status, '') != 'cancelled'
    group by psdd.purchase_order_detail_id
),
direct_delivery as (
    select
        pdd.purchase_order_detail_id,
        sum(coalesce(pdd.delivery_qty, 0)) as outsource_plan_qty,
        sum(coalesce(pdd.processor_confirmed_qty, 0)) as outsource_processor_qty,
        sum(coalesce(pdd.company_confirmed_qty, 0)) as outsource_company_qty
    from purchase_direct_delivery pdd
    where coalesce(pdd.is_deleted, 0) != 1
      and coalesce(pdd.status, '') != 'cancelled'
    group by pdd.purchase_order_detail_id
),
factory_inbound as (
    select
        mid.order_detail_id as purchase_order_detail_id,
        sum(coalesce(mid.inbound_quantity, 0)) as factory_inbound_qty
    from material_inbound_detail mid
    join material_inbound mi on mi.id = mid.inbound_id
    where coalesce(mi.is_deleted, 0) != 1
      and coalesce(mi.status, 0) = 1
    group by mid.order_detail_id
)
select
    pod.id as purchase_order_detail_id,
    pod.order_no,
    pod.material_no,
    pod.material_name,
    pod.quantity as order_qty,
    coalesce(sd.factory_delivery_qty, 0) as factory_delivery_qty,
    coalesce(sd.factory_received_qty, 0) as factory_delivery_received_qty,
    coalesce(fi.factory_inbound_qty, 0) as factory_inbound_qty,
    coalesce(sd.outsource_delivery_qty, 0) as outsource_supplier_delivery_qty,
    coalesce(dd.outsource_plan_qty, 0) as outsource_direct_delivery_qty,
    coalesce(dd.outsource_processor_qty, 0) as outsource_processor_qty,
    coalesce(dd.outsource_company_qty, 0) as outsource_company_qty,
    case
        when coalesce(sd.factory_delivery_qty, 0) + coalesce(sd.outsource_delivery_qty, 0) > coalesce(pod.quantity, 0)
            then 'delivery quantity exceeds order quantity'
        when coalesce(fi.factory_inbound_qty, 0) > coalesce(sd.factory_delivery_qty, 0)
            then 'factory inbound quantity exceeds factory delivery quantity'
        when coalesce(dd.outsource_company_qty, 0) > coalesce(dd.outsource_processor_qty, 0)
            then 'outsource company confirmed quantity exceeds processor confirmed quantity'
        when coalesce(dd.outsource_processor_qty, 0) > coalesce(sd.outsource_delivery_qty, dd.outsource_plan_qty, 0)
            then 'outsource processor confirmed quantity exceeds outsource supplier delivery quantity'
        else ''
    end as issue
from purchase_order_detail pod
left join supplier_delivery sd on sd.purchase_order_detail_id = pod.id
left join direct_delivery dd on dd.purchase_order_detail_id = pod.id
left join factory_inbound fi on fi.purchase_order_detail_id = pod.id
where
    coalesce(sd.factory_delivery_qty, 0) > 0
    or coalesce(fi.factory_inbound_qty, 0) > 0
    or coalesce(sd.outsource_delivery_qty, 0) > 0
    or coalesce(dd.outsource_plan_qty, 0) > 0
order by pod.id;

-- 4. Purchase order detail execution fields versus flow summary.
with flow_summary as (
    select
        pod.id as purchase_order_detail_id,
        coalesce(sum(mid.inbound_quantity), 0) as actual_factory_inbound_qty
    from purchase_order_detail pod
    left join material_inbound_detail mid on mid.order_detail_id = pod.id
    left join material_inbound mi on mi.id = mid.inbound_id
        and coalesce(mi.is_deleted, 0) != 1
        and coalesce(mi.status, 0) = 1
    group by pod.id
)
select
    pod.id as purchase_order_detail_id,
    pod.order_no,
    pod.material_no,
    pod.material_name,
    pod.quantity as order_qty,
    pod.inbound_quantity as detail_inbound_qty,
    fs.actual_factory_inbound_qty
from purchase_order_detail pod
join flow_summary fs on fs.purchase_order_detail_id = pod.id
where coalesce(pod.inbound_quantity, 0) != coalesce(fs.actual_factory_inbound_qty, 0)
order by pod.id;
