-- Fix duplicate steel material masters for mold M250238-P4.
-- Background:
-- GL000001-GL000004 were created with the legacy identity key at 2026-05-27 13:58.
-- GL000056-GL000059 were created later with the same mold/part/material/size, but
-- material_name was incorrectly stored as the part name. They have no business usage.

begin;

with duplicate_materials as (
    select m.id
    from material m
    join mold mo on mo.id = m.mold_id
    join part p on p.id = m.part_id
    where mo.mold_no = 'M250238-P4'
      and p.part_no in ('B2-02', 'B2-03', 'B2-04', 'B2-05')
      and m.material_no in ('GL000056', 'GL000057', 'GL000058', 'GL000059')
      and m.material_name = p.part_name
      and coalesce(m.is_deleted, 0) = 0
      and not exists (select 1 from material_requirement mr where mr.material_id = m.id)
      and not exists (select 1 from purchase_request_detail prd where prd.material_id = m.id)
      and not exists (select 1 from purchase_order_detail pod where pod.material_id = m.id)
      and not exists (select 1 from material_inbound_detail mid where mid.material_id = m.id)
      and not exists (select 1 from material_supplier ms where ms.material_id = m.id and coalesce(ms.is_deleted, 0) = 0)
      and not exists (select 1 from bom b where b.material_id = m.id and coalesce(b.is_deleted, 0) = 0)
      and not exists (select 1 from work_order_material_reservation womr where womr.material_id = m.id and coalesce(womr.is_deleted, 0) = 0)
      and not exists (select 1 from material_batch mb where mb.material_id = m.id)
)
update material m
set is_deleted = 1,
    status = 'disabled',
    disabled_reason = 'duplicate dirty data before material identity alignment',
    disabled_at = now(),
    updated_at = now()
from duplicate_materials d
where m.id = d.id;

commit;
