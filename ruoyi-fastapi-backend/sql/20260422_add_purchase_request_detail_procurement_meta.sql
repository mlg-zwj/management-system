-- 采购申请明细补充阶段二字段：物料分类、采购策略

ALTER TABLE public.purchase_request_detail
    ADD COLUMN IF NOT EXISTS material_category VARCHAR(50);

COMMENT ON COLUMN public.purchase_request_detail.material_category IS '物料分类：hardware_standard/steel_plate/auxiliary/project_custom/outsource_supply';

ALTER TABLE public.purchase_request_detail
    ADD COLUMN IF NOT EXISTS procurement_strategy VARCHAR(50);

COMMENT ON COLUMN public.purchase_request_detail.procurement_strategy IS '采购策略：hardware_standard/steel_plate/auxiliary/project_custom/outsource_supply';
