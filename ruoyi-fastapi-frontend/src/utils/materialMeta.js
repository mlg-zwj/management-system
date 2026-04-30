export const MATERIAL_TYPE_OPTIONS = [
  { label: "标准料", value: "standard" },
  { label: "定制料基础档案", value: "custom" },
];

export const MATERIAL_CATEGORY_OPTIONS = [
  { label: "项目定制", value: "project_custom" },
  { label: "模具", value: "mold" },
  { label: "五金", value: "hardware_standard" },
  { label: "钢料", value: "steel_plate" },
  { label: "试模料", value: "trial_material" },
  { label: "固定资产", value: "fixed_asset" },
  { label: "辅料", value: "auxiliary" },
  { label: "办公用品", value: "office_supply" },
  { label: "服务", value: "service" },
  { label: "杂项", value: "misc" },
  { label: "包装物料", value: "packaging_material" },
  { label: "委外供料", value: "outsource_supply" },
];

export const INVENTORY_MODE_OPTIONS = [
  { label: "按标准物料管理", value: "by_material" },
  { label: "按实例管理", value: "by_instance" },
];

export const OWNERSHIP_MODE_OPTIONS = [
  { label: "直接归属", value: "direct_assign" },
  { label: "分配可用", value: "allocate_after_inbound" },
];

export const DIMENSION_CONTROL_MODE_OPTIONS = [
  { label: "不启用", value: "none" },
  { label: "尺寸管控", value: "size_only" },
  { label: "尺寸 + 重量管控", value: "size_weight" },
];

export const REQUIREMENT_SCOPE_OPTIONS = [
  { label: "独占料", value: "part" },
  { label: "共料板", value: "shared_group" },
];

function fallbackOptionLabel(options, value) {
  return options.find((item) => item.value === value)?.label || value || "-";
}

function cleanText(value) {
  return String(value || "").trim();
}

export function normalizeMaterialCategory(value, fallback = "hardware_standard") {
  const normalized = cleanText(value).toLowerCase();
  if (MATERIAL_CATEGORY_OPTIONS.some((item) => item.value === normalized)) {
    return normalized;
  }
  if (!normalized) {
    return fallback;
  }
  if (normalized.includes("模具")) {
    return "mold";
  }
  if (normalized.includes("试模")) {
    return "trial_material";
  }
  if (normalized.includes("固定资产")) {
    return "fixed_asset";
  }
  if (normalized.includes("办公用品")) {
    return "office_supply";
  }
  if (normalized.includes("服务")) {
    return "service";
  }
  if (normalized.includes("杂项")) {
    return "misc";
  }
  if (normalized.includes("包装物料") || normalized.includes("包装")) {
    return "packaging_material";
  }
  if (normalized.includes("生产相关")) {
    return "auxiliary";
  }
  if (normalized.includes("五金件")) {
    return "hardware_standard";
  }
  if (normalized.includes("辅") || normalized.includes("耗材") || normalized.includes("aux")) {
    return "auxiliary";
  }
  if (normalized.includes("钢") || normalized.includes("材") || normalized.includes("steel") || normalized.includes("plate")) {
    return "steel_plate";
  }
  if (normalized.includes("项目") || normalized.includes("定制") || normalized.includes("custom") || normalized.includes("project")) {
    return "project_custom";
  }
  if (normalized.includes("委外") || normalized.includes("outsource")) {
    return "outsource_supply";
  }
  return "hardware_standard";
}

export function normalizeMaterialType(value, materialCategory) {
  const normalized = cleanText(value).toLowerCase();
  if (MATERIAL_TYPE_OPTIONS.some((item) => item.value === normalized)) {
    return normalized;
  }
  if (normalized.includes("定制") || normalized.includes("custom")) {
    return "custom";
  }
  if (normalizeMaterialCategory(materialCategory) === "steel_plate") {
    return "custom";
  }
  return "standard";
}

export function normalizeInventoryMode(value, materialCategory) {
  const normalized = cleanText(value).toLowerCase();
  if (INVENTORY_MODE_OPTIONS.some((item) => item.value === normalized)) {
    return normalized;
  }
  if (normalized.includes("instance")) {
    return "by_instance";
  }
  if (normalizeMaterialCategory(materialCategory) === "steel_plate") {
    return "by_instance";
  }
  return "by_material";
}

export function normalizeOwnershipMode(value, materialCategory) {
  const normalized = cleanText(value).toLowerCase();
  if (OWNERSHIP_MODE_OPTIONS.some((item) => item.value === normalized)) {
    return normalized;
  }
  if (normalized.includes("direct") || normalized.includes("assign")) {
    return "direct_assign";
  }
  if (normalized.includes("allocate") || normalized.includes("allocation")) {
    return "allocate_after_inbound";
  }
  if (normalizeMaterialCategory(materialCategory) === "steel_plate") {
    return "direct_assign";
  }
  return "allocate_after_inbound";
}

export function normalizeDimensionControlMode(value, materialCategory) {
  const normalized = cleanText(value).toLowerCase();
  if (DIMENSION_CONTROL_MODE_OPTIONS.some((item) => item.value === normalized)) {
    return normalized;
  }
  if (normalized.includes("weight")) {
    return "size_weight";
  }
  if (normalized.includes("size") || normalized.includes("dimension")) {
    return "size_only";
  }
  if (normalizeMaterialCategory(materialCategory) === "steel_plate") {
    return "size_weight";
  }
  return "none";
}

export function labelMaterialType(value) {
  return fallbackOptionLabel(MATERIAL_TYPE_OPTIONS, normalizeMaterialType(value));
}

export function labelMaterialCategory(value, fallback = "-") {
  if (!value) return fallback;
  return fallbackOptionLabel(MATERIAL_CATEGORY_OPTIONS, normalizeMaterialCategory(value));
}

export function labelInventoryMode(value) {
  return fallbackOptionLabel(INVENTORY_MODE_OPTIONS, normalizeInventoryMode(value));
}

export function labelOwnershipMode(value, materialCategory) {
  return fallbackOptionLabel(OWNERSHIP_MODE_OPTIONS, normalizeOwnershipMode(value, materialCategory));
}

export function labelDimensionControlMode(value) {
  return fallbackOptionLabel(DIMENSION_CONTROL_MODE_OPTIONS, normalizeDimensionControlMode(value));
}

export function labelRequirementScope(value) {
  return fallbackOptionLabel(REQUIREMENT_SCOPE_OPTIONS, value);
}
