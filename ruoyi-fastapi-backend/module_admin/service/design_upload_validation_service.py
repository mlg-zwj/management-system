class DesignUploadValidationService:
    @classmethod
    def validate_preview_rows(cls, rows: list[dict], mold_code: str | None, sheet_type: str):
        warnings: list[str] = []
        risk_items: list[dict] = []
        suggestions: list[str] = []

        if not mold_code:
            warnings.append("未识别到模具号，请先人工确认")
            suggestions.append("请先补充正确模具号，再执行导入或变更提交")

        for index, row in enumerate(rows, start=1):
            material_name = str(row.get("materialName") or "").strip()
            specification = str(row.get("specification") or "").strip()
            quantity = row.get("quantity")

            if not material_name:
                warnings.append(f"第 {index} 行缺少名称")
                risk_items.append({"rowIndex": index, "field": "materialName"})
            if not specification:
                warnings.append(f"第 {index} 行缺少规格")
                risk_items.append({"rowIndex": index, "field": "specification"})
            try:
                qty_value = float(quantity or 0)
            except (TypeError, ValueError):
                qty_value = 0
            if qty_value <= 0:
                warnings.append(f"第 {index} 行数量无效")
                risk_items.append({"rowIndex": index, "field": "quantity"})

        if not rows:
            warnings.append("未解析到可导入明细")
            suggestions.append("请检查上传文件格式或切换正确的清单类型")

        return {"warnings": warnings, "riskItems": risk_items, "suggestions": suggestions, "sheetType": sheet_type}
