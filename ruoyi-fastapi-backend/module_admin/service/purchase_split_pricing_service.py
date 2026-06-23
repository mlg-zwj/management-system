import inspect
import re

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.entity.do.procure_price_do import (
    ProcureHardwarePrice,
    ProcureSteelLongFeeRule,
    ProcureSteelPrice,
    ProcureSteelPriceSupplier,
)


class PurchaseSplitPricingService:
    @staticmethod
    def _to_number(value) -> float:
        try:
            return round(float(value or 0), 3)
        except (TypeError, ValueError):
            return 0.0

    @staticmethod
    def _clean_text(value) -> str | None:
        text = str(value or '').strip()
        return text or None

    @staticmethod
    def _optional_int(value) -> int | None:
        if value is None or value == '':
            return None
        return int(value)

    @classmethod
    def _derive_biz_type(cls, row: dict) -> str:
        return cls._clean_text(row.get('biz_type')) or cls._clean_text(row.get('material_category')) or 'general'

    @classmethod
    def _resolve_steel_length(cls, *, length, specification: str | None) -> float | None:
        if length is not None and length != '':
            return cls._to_number(length)
        normalized_specification = cls._clean_text(specification)
        if not normalized_specification:
            return None
        dimensions = re.findall(r'\d+(?:\.\d+)?', normalized_specification)
        if not dimensions:
            return None
        return max(cls._to_number(item) for item in dimensions)

    @classmethod
    def _is_steel_biz_type(cls, biz_type: str | None) -> bool:
        normalized = (cls._clean_text(biz_type) or '').lower()
        return normalized in {'steel', 'steel_plate'}

    @classmethod
    def _is_hardware_biz_type(cls, biz_type: str | None) -> bool:
        normalized = (cls._clean_text(biz_type) or '').lower()
        return normalized in {'hardware', 'hardware_standard'}

    @classmethod
    def _calculate_remaining_weight(cls, row: dict) -> float:
        total_weight = cls._to_number(row.get('weight'))
        if total_weight <= 0:
            return 0.0
        total_quantity = cls._to_number(row.get('quantity'))
        remaining_quantity = cls._to_number(row.get('remaining_quantity'))
        if total_quantity <= 0:
            return total_weight
        return round(total_weight * remaining_quantity / total_quantity, 3)

    @classmethod
    def _calculate_split_total_price(
        cls,
        row: dict,
        *,
        unit_price: float | None,
        biz_type: str | None,
        long_fee_price: float | None = None,
    ) -> float:
        normalized_unit_price = float(unit_price or 0)
        if cls._is_steel_biz_type(biz_type):
            weight_amount = cls._calculate_remaining_weight(row) * normalized_unit_price
            long_fee_amount = cls._to_number(row.get('remaining_quantity')) * float(long_fee_price or 0)
            return round(weight_amount + long_fee_amount, 2)
        return round(cls._to_number(row.get('remaining_quantity')) * normalized_unit_price, 2)

    @classmethod
    async def _load_active_steel_price_rows(
        cls,
        db: AsyncSession,
        *,
        material_mark: str | None,
    ) -> list[ProcureSteelPrice]:
        normalized_mark = cls._clean_text(material_mark)
        if not normalized_mark or not hasattr(db, 'execute'):
            return []
        result = await db.execute(
            select(ProcureSteelPrice)
            .where(
                func.upper(ProcureSteelPrice.material_mark) == func.upper(normalized_mark),
                ProcureSteelPrice.effective_status == 'active',
                ProcureSteelPrice.approval_status == 'approved',
                or_(ProcureSteelPrice.expire_date.is_(None), ProcureSteelPrice.expire_date >= func.now()),
                ProcureSteelPrice.is_deleted == 0,
            )
            .order_by(ProcureSteelPrice.unit_price.asc(), ProcureSteelPrice.id.asc())
        )
        scalars_result = result.scalars()
        if inspect.isawaitable(scalars_result):
            scalars_result = await scalars_result
        if not hasattr(scalars_result, 'all'):
            return []
        rows = scalars_result.all()
        if inspect.isawaitable(rows):
            rows = await rows
        return await cls._attach_steel_price_supplier_ids(db, list(rows))

    @classmethod
    async def _load_active_hardware_price_rows(
        cls,
        db: AsyncSession,
        *,
        material_no: str | None,
        material_name: str | None,
    ) -> list[ProcureHardwarePrice]:
        normalized_no = cls._clean_text(material_no)
        normalized_name = cls._clean_text(material_name)
        if not (normalized_no or normalized_name) or not hasattr(db, 'execute'):
            return []
        conditions = [
            ProcureHardwarePrice.effective_status == 'active',
            ProcureHardwarePrice.approval_status == 'approved',
            or_(ProcureHardwarePrice.expire_date.is_(None), ProcureHardwarePrice.expire_date >= func.now()),
            ProcureHardwarePrice.is_deleted == 0,
        ]
        if normalized_no and normalized_name:
            conditions.append(
                or_(
                    func.upper(ProcureHardwarePrice.material_no) == func.upper(normalized_no),
                    func.upper(ProcureHardwarePrice.material_name) == func.upper(normalized_name),
                )
            )
        elif normalized_no:
            conditions.append(func.upper(ProcureHardwarePrice.material_no) == func.upper(normalized_no))
        else:
            conditions.append(func.upper(ProcureHardwarePrice.material_name) == func.upper(normalized_name))
        result = await db.execute(
            select(ProcureHardwarePrice)
            .where(*conditions)
            .order_by(ProcureHardwarePrice.unit_price.asc(), ProcureHardwarePrice.id.asc())
        )
        scalars_result = result.scalars()
        if inspect.isawaitable(scalars_result):
            scalars_result = await scalars_result
        if not hasattr(scalars_result, 'all'):
            return []
        rows = scalars_result.all()
        if inspect.isawaitable(rows):
            rows = await rows
        return list(rows)

    @classmethod
    def _hardware_price_matches(cls, price_row: ProcureHardwarePrice, row: dict) -> bool:
        row_no = cls._clean_text(row.get('material_no'))
        price_no = cls._clean_text(getattr(price_row, 'material_no', None))
        if row_no and price_no and row_no.lower() != price_no.lower():
            return False
        row_name = cls._clean_text(row.get('material_name'))
        price_name = cls._clean_text(getattr(price_row, 'material_name', None))
        if row_name and price_name and row_name.lower() != price_name.lower():
            return False
        row_spec = cls._clean_text(row.get('specification'))
        price_spec = cls._clean_text(getattr(price_row, 'specification', None))
        if row_spec and price_spec and row_spec.lower() != price_spec.lower():
            return False
        row_brand = cls._clean_text(row.get('brand'))
        price_brand = cls._clean_text(getattr(price_row, 'brand', None))
        if row_brand and price_brand and row_brand.lower() != price_brand.lower():
            return False
        return True

    @classmethod
    def _pick_lowest_hardware_price_row(
        cls,
        price_rows: list[ProcureHardwarePrice],
        *,
        row: dict,
        supplier_id: int | None = None,
    ):
        scoped_rows = [
            price_row
            for price_row in price_rows
            if cls._hardware_price_matches(price_row, row)
            and (
                supplier_id is None
                or getattr(price_row, 'supplier_id', None) is None
                or int(getattr(price_row, 'supplier_id')) == int(supplier_id)
            )
        ]
        if not scoped_rows and supplier_id is not None:
            scoped_rows = [price_row for price_row in price_rows if cls._hardware_price_matches(price_row, row)]
        if not scoped_rows:
            return None
        return min(
            scoped_rows,
            key=lambda item: (
                float(getattr(item, 'unit_price', 0) or 0),
                int(getattr(item, 'id', 0) or 0),
            ),
        )

    @classmethod
    async def _attach_steel_price_supplier_ids(cls, db: AsyncSession, rows: list[ProcureSteelPrice]) -> list[ProcureSteelPrice]:
        if not rows or not hasattr(db, 'execute'):
            return rows
        price_ids = [
            int(getattr(item, 'id'))
            for item in rows
            if getattr(item, 'id', None) is not None
        ]
        if not price_ids:
            return rows
        result = await db.execute(
            select(ProcureSteelPriceSupplier).where(
                ProcureSteelPriceSupplier.steel_price_id.in_(price_ids),
                ProcureSteelPriceSupplier.is_deleted == 0,
            )
        )
        scalars_result = result.scalars()
        if inspect.isawaitable(scalars_result):
            scalars_result = await scalars_result
        if not hasattr(scalars_result, 'all'):
            return rows
        supplier_rows = scalars_result.all()
        if inspect.isawaitable(supplier_rows):
            supplier_rows = await supplier_rows
        supplier_map: dict[int, list[int]] = {}
        for supplier_row in supplier_rows:
            price_id = getattr(supplier_row, 'steel_price_id', None)
            supplier_id = getattr(supplier_row, 'supplier_id', None)
            if price_id is None or supplier_id is None:
                continue
            supplier_map.setdefault(int(price_id), []).append(int(supplier_id))
        for row in rows:
            price_id = getattr(row, 'id', None)
            if price_id is None:
                continue
            bound_supplier_ids = supplier_map.get(int(price_id), [])
            if bound_supplier_ids:
                setattr(row, 'supplier_ids', bound_supplier_ids)
        return rows

    @classmethod
    def _steel_price_supplier_ids(cls, row) -> set[int]:
        supplier_ids: set[int] = set()
        raw_supplier_ids = getattr(row, 'supplier_ids', None)
        if isinstance(raw_supplier_ids, (list, tuple, set)):
            for item in raw_supplier_ids:
                if item is not None:
                    supplier_ids.add(int(item))
        supplier_list = getattr(row, 'supplier_list', None)
        if isinstance(supplier_list, list):
            for item in supplier_list:
                supplier_id = item.get('supplierId') if isinstance(item, dict) else getattr(item, 'supplier_id', None)
                if supplier_id is not None:
                    supplier_ids.add(int(supplier_id))
        supplier_id = getattr(row, 'supplier_id', None)
        if supplier_id is not None:
            supplier_ids.add(int(supplier_id))
        return supplier_ids

    @classmethod
    def _steel_price_applies_to_supplier(cls, row, supplier_id: int | None) -> bool:
        if supplier_id is None:
            return True
        supplier_ids = cls._steel_price_supplier_ids(row)
        return int(supplier_id) in supplier_ids if supplier_ids else False

    @classmethod
    async def _load_active_steel_long_fee_rules(
        cls,
        db: AsyncSession,
        *,
        supplier_id: int | None,
        material_mark: str | None,
    ) -> list[ProcureSteelLongFeeRule]:
        normalized_mark = cls._clean_text(material_mark)
        if supplier_id is None or not normalized_mark or not hasattr(db, 'execute'):
            return []
        result = await db.execute(
            select(ProcureSteelLongFeeRule)
            .where(
                ProcureSteelLongFeeRule.supplier_id == int(supplier_id),
                func.upper(ProcureSteelLongFeeRule.material_mark) == func.upper(normalized_mark),
                ProcureSteelLongFeeRule.effective_status == 'active',
                ProcureSteelLongFeeRule.approval_status == 'approved',
                or_(ProcureSteelLongFeeRule.expire_date.is_(None), ProcureSteelLongFeeRule.expire_date >= func.now()),
                ProcureSteelLongFeeRule.is_deleted == 0,
            )
            .order_by(ProcureSteelLongFeeRule.length_start.asc(), ProcureSteelLongFeeRule.id.asc())
        )
        scalars_result = result.scalars()
        if inspect.isawaitable(scalars_result):
            scalars_result = await scalars_result
        if not hasattr(scalars_result, 'all'):
            return []
        rows = scalars_result.all()
        if inspect.isawaitable(rows):
            rows = await rows
        return list(rows)

    @classmethod
    def _pick_lowest_steel_price_row(
        cls,
        price_rows: list[ProcureSteelPrice],
        *,
        specification: str | None,
        supplier_id: int | None = None,
        require_supplier_match: bool = False,
    ):
        del specification
        scoped_rows = [
            row
            for row in price_rows
            if cls._steel_price_applies_to_supplier(row, supplier_id)
        ]
        if not scoped_rows and supplier_id is not None and not require_supplier_match:
            scoped_rows = price_rows
        if not scoped_rows:
            return None
        return min(
            scoped_rows,
            key=lambda row: (
                float(getattr(row, 'unit_price', 0) or 0),
                int(getattr(row, 'id', 0) or 0),
            ),
        )

    @classmethod
    def _pick_matching_steel_long_fee_rule(
        cls,
        fee_rules: list[ProcureSteelLongFeeRule],
        *,
        length: float | None,
    ):
        if length is None:
            return None
        for rule in fee_rules:
            try:
                start = float(getattr(rule, 'length_start', 0) or 0)
                end = float(getattr(rule, 'length_end', 0) or 0)
            except (TypeError, ValueError):
                continue
            if start <= float(length) < end:
                return rule
        return None

    @classmethod
    async def _enrich_rows_with_split_pricing(
        cls,
        db: AsyncSession,
        rows: list[dict],
        *,
        workbench_service=None,
    ) -> list[dict]:
        if not rows:
            return []
        service = workbench_service or cls
        steel_price_cache: dict[str, list[ProcureSteelPrice]] = {}
        hardware_price_cache: dict[str, list[ProcureHardwarePrice]] = {}
        enriched_rows: list[dict] = []
        for row in rows:
            enriched_row = dict(row)
            biz_type = service._derive_biz_type(enriched_row)
            unit_price = float(enriched_row.get('unit_price')) if enriched_row.get('unit_price') is not None else None
            final_price_source = service._clean_text(enriched_row.get('final_price_source')) or None
            if unit_price is None and service._is_steel_biz_type(biz_type):
                material_mark = service._clean_text(enriched_row.get('material_mark'))
                if material_mark:
                    if material_mark not in steel_price_cache:
                        steel_price_cache[material_mark] = await service._load_active_steel_price_rows(
                            db,
                            material_mark=material_mark,
                        )
                    matched_price = service._pick_lowest_steel_price_row(
                        steel_price_cache.get(material_mark, []),
                        specification=enriched_row.get('specification'),
                        supplier_id=service._optional_int(enriched_row.get('supplier_id')),
                    )
                    if matched_price is not None and getattr(matched_price, 'unit_price', None) is not None:
                        base_unit_price = float(matched_price.unit_price)
                        matched_fee_rule = await service._load_active_steel_long_fee_rules(
                            db,
                            supplier_id=getattr(matched_price, 'supplier_id', None),
                            material_mark=material_mark,
                        )
                        selected_fee_rule = service._pick_matching_steel_long_fee_rule(
                            matched_fee_rule,
                            length=service._resolve_steel_length(
                                length=enriched_row.get('length'),
                                specification=enriched_row.get('specification'),
                            ),
                        )
                        long_fee_price = (
                            float(getattr(selected_fee_rule, 'fee_price', 0) or 0) if selected_fee_rule is not None else 0.0
                        )
                        unit_price = base_unit_price
                        final_price_source = (
                            final_price_source or ('steel_weight_price+steel_long_fee' if long_fee_price else 'steel_weight_price')
                        )
                        enriched_row['steel_base_unit_price'] = base_unit_price
                        enriched_row['steel_long_fee_rule_id'] = (
                            int(getattr(selected_fee_rule, 'id')) if selected_fee_rule is not None else None
                        )
                        enriched_row['steel_long_fee_price'] = long_fee_price if long_fee_price else None
            if unit_price is None and service._is_hardware_biz_type(biz_type):
                material_no = service._clean_text(enriched_row.get('material_no'))
                material_name = service._clean_text(enriched_row.get('material_name'))
                cache_key = f"{(material_no or '').upper()}|{(material_name or '').upper()}"
                if cache_key not in hardware_price_cache:
                    hardware_price_cache[cache_key] = await service._load_active_hardware_price_rows(
                        db,
                        material_no=material_no,
                        material_name=material_name,
                    )
                matched_price = service._pick_lowest_hardware_price_row(
                    hardware_price_cache.get(cache_key, []),
                    row=enriched_row,
                    supplier_id=service._optional_int(enriched_row.get('supplier_id')),
                )
                if matched_price is not None and getattr(matched_price, 'unit_price', None) is not None:
                    unit_price = float(getattr(matched_price, 'unit_price'))
                    final_price_source = final_price_source or f"hardware_price:{getattr(matched_price, 'id', '')}"
                    if enriched_row.get('supplier_id') is None and getattr(matched_price, 'supplier_id', None) is not None:
                        enriched_row['supplier_id'] = int(getattr(matched_price, 'supplier_id'))
                        enriched_row['supplier_name'] = service._clean_text(getattr(matched_price, 'supplier_name', None))
            enriched_row['unit_price'] = unit_price
            enriched_row['final_price_source'] = final_price_source
            enriched_row['total_price'] = service._calculate_split_total_price(
                enriched_row,
                unit_price=unit_price,
                biz_type=biz_type,
                long_fee_price=enriched_row.get('steel_long_fee_price'),
            )
            enriched_rows.append(enriched_row)
        return enriched_rows

    @classmethod
    async def _enrich_hardware_rows_with_split_pricing(
        cls,
        db: AsyncSession,
        rows: list[dict],
        *,
        workbench_service=None,
    ) -> list[dict]:
        if not rows:
            return []
        service = workbench_service or cls
        hardware_indexes = [
            index
            for index, row in enumerate(rows)
            if service._is_hardware_biz_type(service._derive_biz_type(row))
        ]
        if not hardware_indexes:
            return rows
        hardware_rows = [rows[index] for index in hardware_indexes]
        enriched_hardware_rows = await service._enrich_rows_with_split_pricing(db, hardware_rows)
        result = [dict(row) for row in rows]
        for index, enriched_row in zip(hardware_indexes, enriched_hardware_rows):
            result[index] = enriched_row
        return result
