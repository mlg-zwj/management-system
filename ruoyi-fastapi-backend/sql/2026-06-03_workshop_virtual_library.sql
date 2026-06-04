BEGIN;

ALTER TABLE part_inventory_flow
    DROP CONSTRAINT IF EXISTS ck_part_inventory_flow_business_type,
    ADD CONSTRAINT ck_part_inventory_flow_business_type
        CHECK (business_type IN (
            'virtual_inbound',
            'virtual_outbound',
            'virtual_to_semi_finished',
            'outsource_outbound',
            'material_outbound',
            'supplier_direct_outbound',
            'outsource_inbound',
            'finished_inbound',
            'semi_finished_to_production',
            'manual_adjust'
        ));

CREATE INDEX IF NOT EXISTS idx_virtual_inventory_workshop_source
    ON virtual_inventory (source_system, work_order_no, part_no, operation_id, status, available_quantity);

CREATE INDEX IF NOT EXISTS idx_part_inventory_flow_virtual_business
    ON part_inventory_flow (business_type, inventory_id, inventory_no, callback_ref);

COMMIT;
