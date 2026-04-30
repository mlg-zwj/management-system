export const PROCUREMENT_META_LABELS = {
  project_custom: "项目非标",
  mold: "模具",
  hardware_standard: "五金",
  steel_plate: "钢料",
  trial_material: "试模料",
  fixed_asset: "固定资产",
  auxiliary: "辅料",
  office_supply: "办公用品",
  service: "服务",
  misc: "杂项",
  packaging_material: "包装物料",
  outsource_supply: "委外供料",
};

function cleanText(value) {
  return String(value || "").trim();
}

export function normalizeProcurementCategory(value, fallbackCategory = "hardware_standard") {
  const normalized = cleanText(value).toLowerCase();
  if (PROCUREMENT_META_LABELS[normalized]) {
    return normalized;
  }
  if (!normalized) {
    return fallbackCategory;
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
  if (normalized.includes("钢") || normalized.includes("材") || normalized.includes("steel") || normalized.includes("plate") || normalized.includes("模架")) {
    return "steel_plate";
  }
  if (
    normalized.includes("五金") ||
    normalized.includes("标准件") ||
    normalized.includes("标准") ||
    normalized.includes("hardware") ||
    normalized.includes("铜") ||
    normalized.includes("配件")
  ) {
    return "hardware_standard";
  }
  if (normalized.includes("项目") || normalized.includes("非标") || normalized.includes("custom") || normalized.includes("project")) {
    return "project_custom";
  }
  if (normalized.includes("委外") || normalized.includes("outsource")) {
    return "outsource_supply";
  }
  return fallbackCategory;
}

export function labelProcurementCategory(value, fallbackCategory = "hardware_standard") {
  const category = normalizeProcurementCategory(value, fallbackCategory);
  return PROCUREMENT_META_LABELS[category] || category || "-";
}

export function enrichProcurementCategory(source = {}, fallbackCategory = "hardware_standard") {
  const materialCategory = normalizeProcurementCategory(
    source.materialCategory ?? source.material_category ?? source.category,
    fallbackCategory
  );
  return {
    ...source,
    materialCategory,
    materialCategoryLabel: PROCUREMENT_META_LABELS[materialCategory] || materialCategory || "-",
  };
}
