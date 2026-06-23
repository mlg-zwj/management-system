import re


class DesignUploadValidationService:
    HARDWARE_CODE_FIELDS = (
        "item_code_full",
        "itemCodeFull",
        "item_code",
        "itemCode",
        "material_no",
        "materialNo",
        "material_code",
        "materialCode",
        "code",
    )
    HARDWARE_SIZE_WORD_PATTERN = re.compile(
        r"(直径|尺寸|规格|型号|大小|长度|宽度|高度|厚度|外径|内径|dia(?:meter)?|size|spec|mm)",
        re.IGNORECASE,
    )
    HARDWARE_SIZE_SUFFIX_PATTERN = re.compile(r"(?<=\d)[lwhdt](?=$|[\d\s._*/\\\-+×xX])", re.IGNORECASE)

    @classmethod
    def _row_value(cls, row: dict, *field_names: str):
        for field_name in field_names:
            if field_name in row:
                return row.get(field_name)
        return None

    @classmethod
    def _text(cls, value) -> str:
        return str(value or "").strip()

    @classmethod
    def _number(cls, value) -> float:
        try:
            return float(value or 0)
        except (TypeError, ValueError):
            return 0

    @classmethod
    def _hardware_item_code(cls, row: dict) -> str:
        return cls._text(cls._row_value(row, *cls.HARDWARE_CODE_FIELDS))

    @classmethod
    def _is_invalid_hardware_item_code(cls, code: str) -> bool:
        value = cls._text(code)
        if not value:
            return True

        compact = re.sub(r"\s+", "", value)
        if re.fullmatch(r"\d+(?:[.,]\d+)?", compact):
            return True

        without_size_words = cls.HARDWARE_SIZE_WORD_PATTERN.sub("", compact)
        without_size_suffixes = cls.HARDWARE_SIZE_SUFFIX_PATTERN.sub("", without_size_words)
        residue = re.sub(r"[\d\s._,;:：/\\\-+*×xX()（）\[\]{}<>ΦφØø⌀#号]+", "", without_size_suffixes)
        return not residue

    @classmethod
    def _add_issue(
        cls,
        messages: list[str],
        risk_items: list[dict],
        row_index: int | None,
        field: str,
        message: str,
        severity: str,
    ) -> None:
        messages.append(message)
        item = {"field": field, "message": message, "severity": severity}
        if row_index is not None:
            item["rowIndex"] = row_index
        risk_items.append(item)

    @classmethod
    def validate_preview_rows(cls, rows: list[dict], mold_code: str | None, sheet_type: str):
        errors: list[str] = []
        warnings: list[str] = []
        risk_items: list[dict] = []
        suggestions: list[str] = []

        if not mold_code:
            cls._add_issue(
                errors,
                risk_items,
                None,
                "mold_code",
                "Mold code is required before validation or import.",
                "error",
            )
            suggestions.append("Fill the corrected mold code, then validate again.")

        if sheet_type not in {"steel", "hardware"}:
            cls._add_issue(
                errors,
                risk_items,
                None,
                "sheet_type",
                "Sheet type must be steel or hardware.",
                "error",
            )

        for index, row in enumerate(rows, start=1):
            row_index = int(cls._row_value(row, "rowIndex", "row_index") or index)
            material_name = cls._text(cls._row_value(row, "item_name", "materialName"))
            specification = cls._text(cls._row_value(row, "spec_raw", "specification"))
            quantity = cls._row_value(row, "qty", "quantity")
            qty_value = cls._number(quantity)

            if not material_name:
                cls._add_issue(errors, risk_items, row_index, "item_name", f"Row {row_index} missing item name.", "error")
            if not specification:
                cls._add_issue(errors, risk_items, row_index, "spec_raw", f"Row {row_index} missing specification.", "error")
            if qty_value <= 0:
                cls._add_issue(errors, risk_items, row_index, "qty", f"Row {row_index} quantity must be greater than 0.", "error")

            if sheet_type == "steel":
                material_mark = cls._text(cls._row_value(row, "material_mark", "materialMark"))
                material_type = cls._text(cls._row_value(row, "material_type", "materialType"))
                weight = cls._row_value(row, "weight")
                if not material_mark:
                    cls._add_issue(
                        errors,
                        risk_items,
                        row_index,
                        "material_mark",
                        f"Row {row_index} missing steel material mark.",
                        "error",
                    )
                if not material_type:
                    cls._add_issue(
                        errors,
                        risk_items,
                        row_index,
                        "material_type",
                        f"Row {row_index} missing steel material type.",
                        "error",
                    )
                if cls._number(weight) <= 0:
                    cls._add_issue(
                        errors,
                        risk_items,
                        row_index,
                        "weight",
                        f"Row {row_index} steel weight is not parseable.",
                        "error",
                    )

            if sheet_type == "hardware":
                item_code = cls._hardware_item_code(row)
                if cls._is_invalid_hardware_item_code(item_code):
                    cls._add_issue(
                        errors,
                        risk_items,
                        row_index,
                        "item_code_full",
                        f"Row {row_index} hardware item code is invalid or missing.",
                        "error",
                    )

                brand = cls._text(cls._row_value(row, "brand"))
                remark = cls._text(cls._row_value(row, "remark"))
                if not brand and not remark:
                    cls._add_issue(
                        warnings,
                        risk_items,
                        row_index,
                        "brand",
                        f"Row {row_index} has no brand or remark for supplier matching.",
                        "warning",
                    )

        if not rows:
            cls._add_issue(errors, risk_items, None, "preview_rows", "No importable rows parsed.", "error")
            suggestions.append("Check the uploaded file layout or switch to the correct sheet type.")

        if errors:
            warnings.extend(errors)

        return {
            "errors": errors,
            "warnings": warnings,
            "riskItems": risk_items,
            "suggestions": suggestions,
            "sheetType": sheet_type,
            "canImport": not errors,
        }
