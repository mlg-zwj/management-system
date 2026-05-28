-- Supplier delivery flow closure fields.
-- This migration only adds nullable snapshot fields and default backfill for legacy normal deliveries.

alter table purchase_supplier_delivery
    add column if not exists receive_mode varchar(30) null;
comment on column purchase_supplier_delivery.receive_mode is 'receive mode: company_warehouse/direct_to_outsource';

alter table purchase_supplier_delivery
    add column if not exists receive_site_id bigint null;
comment on column purchase_supplier_delivery.receive_site_id is 'receive site id snapshot';

alter table purchase_supplier_delivery
    add column if not exists receive_site_name varchar(200) null;
comment on column purchase_supplier_delivery.receive_site_name is 'receive site name snapshot';

alter table purchase_supplier_delivery
    add column if not exists receive_site_type varchar(50) null;
comment on column purchase_supplier_delivery.receive_site_type is 'receive site type snapshot: factory/outsource';

alter table purchase_supplier_delivery
    add column if not exists receiver_partner_id bigint null;
comment on column purchase_supplier_delivery.receiver_partner_id is 'receiver partner id snapshot';

alter table purchase_supplier_delivery
    add column if not exists receiver_partner_name varchar(200) null;
comment on column purchase_supplier_delivery.receiver_partner_name is 'receiver partner name snapshot';

alter table purchase_supplier_delivery
    add column if not exists receiver_address varchar(500) null;
comment on column purchase_supplier_delivery.receiver_address is 'receiver address snapshot';

alter table purchase_supplier_delivery
    add column if not exists source_direct_delivery_id bigint null;
comment on column purchase_supplier_delivery.source_direct_delivery_id is 'source purchase direct delivery id when the whole delivery comes from one outsource direct delivery';

alter table purchase_supplier_delivery_detail
    add column if not exists receive_mode varchar(30) null;
comment on column purchase_supplier_delivery_detail.receive_mode is 'receive mode snapshot';

alter table purchase_supplier_delivery_detail
    add column if not exists receive_site_id bigint null;
comment on column purchase_supplier_delivery_detail.receive_site_id is 'receive site id snapshot';

alter table purchase_supplier_delivery_detail
    add column if not exists source_direct_delivery_id bigint null;
comment on column purchase_supplier_delivery_detail.source_direct_delivery_id is 'source purchase direct delivery id';

update purchase_supplier_delivery
set receive_mode = 'company_warehouse',
    receive_site_type = coalesce(receive_site_type, 'factory')
where receive_mode is null
  and coalesce(is_deleted, 0) != 1;

update purchase_supplier_delivery_detail psdd
set receive_mode = coalesce(psdd.receive_mode, psd.receive_mode, 'company_warehouse'),
    receive_site_id = coalesce(psdd.receive_site_id, psd.receive_site_id)
from purchase_supplier_delivery psd
where psd.id = psdd.delivery_id
  and psdd.receive_mode is null
  and coalesce(psd.is_deleted, 0) != 1;

create index if not exists idx_purchase_supplier_delivery_receive_flow
    on purchase_supplier_delivery (receive_mode, receive_site_id, source_direct_delivery_id);

create index if not exists idx_purchase_supplier_delivery_detail_receive_flow
    on purchase_supplier_delivery_detail (receive_mode, receive_site_id, source_direct_delivery_id);
