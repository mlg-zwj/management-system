export type ProductionUploadType = "mold_zip" | "cost_sheet";

export const PRODUCTION_UPLOAD_TYPES: Array<{ value: ProductionUploadType; label: string }> = [
  { value: "mold_zip", label: "模具 ZIP" },
  { value: "cost_sheet", label: "核算清单" },
];

export function productionUploadActionLabel(value: ProductionUploadType) {
  return value === "cost_sheet" ? "上传核算清单" : "上传模具 ZIP";
}

export function productionUploadAccept(value: ProductionUploadType) {
  return value === "cost_sheet" ? ".xlsx,.xls" : ".zip,application/zip,application/x-zip-compressed";
}

export function productionUploadValidationMessage(value: ProductionUploadType, fileName: string) {
  const normalizedName = fileName.toLowerCase();
  if (value === "mold_zip" && !normalizedName.endsWith(".zip")) {
    return "模具 ZIP 仅支持上传 .zip 文件。";
  }
  if (value === "cost_sheet" && !normalizedName.endsWith(".xlsx") && !normalizedName.endsWith(".xls")) {
    return "核算清单仅支持上传 .xlsx 或 .xls 文件。";
  }
  return "";
}
