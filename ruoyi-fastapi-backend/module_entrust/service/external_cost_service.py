"""成本核算库（91 mold_cost_db）只读查询"""
import asyncio
import logging
from decimal import Decimal
from typing import Any, Optional

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from config.external_db import get_cost_db_session_factory
from module_entrust.service.drawing_service import normalize_mold_code

logger = logging.getLogger(__name__)

_COST_ROW_SQL = text("""
    SELECT
        r.part_code,
        r.part_name,
        r.material,
        r.quantity,
        r.length_mm,
        r.width_mm,
        r.thickness_mm,
        r.weight_kg,
        r.heat_treatment,
        r.heat_treatment_unit_price,
        r.heat_treatment_cost,
        r.processing_cost_total,
        r.process_description,
        r.material_unit_price,
        r.single_total_cost,
        r.total_cost,
        s.updated_at AS sheet_updated_at,
        p.project_name
    FROM quote_sheet_rows r
    JOIN quote_sheets s ON r.sheet_id = s.id
    JOIN jobs j ON r.job_id = j.job_id
    JOIN project p ON p.project_name ILIKE :mold_prefix || '%'
    WHERE UPPER(TRIM(r.part_code)) = UPPER(TRIM(:part_no))
      AND j.dwg_file_name ILIKE '%' || :mold_token || '%'
    ORDER BY s.updated_at DESC NULLS LAST, r.updated_at DESC NULLS LAST
    LIMIT 1
""")


def _dec(val: Any) -> Optional[Decimal]:
    if val is None:
        return None
    try:
        return Decimal(str(val))
    except Exception:
        return None


class ExternalCostService:
    @staticmethod
    async def fetch_cost_row(mold_no: str, part_no: str) -> Optional[dict]:
        """按模号+零件号从 91 取最新核算行；模号需能在 project 或 job 文件名中匹配。"""
        factory = get_cost_db_session_factory()
        if not factory:
            logger.warning('[成本库] 未配置 COST_DB 连接')
            return None

        norm = normalize_mold_code(mold_no)
        mold_prefix = norm.split('-')[0] if '-' in norm else norm[:7]
        mold_token = norm.replace('.', '-')

        try:
            async with factory() as session:
                row = (
                    await session.execute(
                        _COST_ROW_SQL,
                        {'part_no': part_no.strip(), 'mold_prefix': mold_prefix, 'mold_token': mold_token},
                    )
                ).mappings().first()
        except (asyncio.TimeoutError, TimeoutError, OSError, ConnectionError) as e:
            logger.warning('[成本库] 连接超时 %s/%s: %s', mold_no, part_no, e)
            return None
        except Exception as e:
            logger.warning('[成本库] 查询异常 %s/%s: %s', mold_no, part_no, e)
            return None

        if not row:
            return None

        qty = _dec(row.get('quantity')) or Decimal('1')
        weight = _dec(row.get('weight_kg'))
        ht_unit = _dec(row.get('heat_treatment_unit_price'))
        ht_cost = _dec(row.get('heat_treatment_cost'))
        proc_cost = _dec(row.get('processing_cost_total'))
        single_total = _dec(row.get('single_total_cost'))

        if ht_cost is None and weight and ht_unit:
            ht_cost = (qty * weight * ht_unit).quantize(Decimal('0.01'))

        total = single_total
        if total is None:
            total = (ht_cost or Decimal('0')) + (proc_cost or Decimal('0'))

        return {
            'part_code': row.get('part_code'),
            'part_name': row.get('part_name'),
            'material': row.get('material'),
            'qty': float(qty),
            'length_mm': float(row['length_mm']) if row.get('length_mm') is not None else None,
            'width_mm': float(row['width_mm']) if row.get('width_mm') is not None else None,
            'thickness_mm': float(row['thickness_mm']) if row.get('thickness_mm') is not None else None,
            'weight_kg': float(weight) if weight is not None else None,
            'heat_treatment': row.get('heat_treatment'),
            'heat_treatment_unit_price': float(ht_unit) if ht_unit is not None else None,
            'heat_treatment_fee': float(ht_cost) if ht_cost is not None else None,
            'processing_fee': float(proc_cost) if proc_cost is not None else None,
            'unit_price': float(ht_unit) if ht_unit is not None else None,
            'total_amount': float(total) if total is not None else None,
            'accounting_process': row.get('process_description'),
            'project_name': row.get('project_name'),
            'matched': True,
        }

    @staticmethod
    async def fetch_cost_rows_batch(
        pairs: list[tuple[str, str]],
        concurrency: int = 6,
    ) -> dict[tuple[str, str], Optional[dict]]:
        """并行查询多行成本，避免上传导入时逐行串行超时。"""
        if not pairs:
            return {}
        factory = get_cost_db_session_factory()
        if not factory:
            return {(m.strip(), p.strip()): None for m, p in pairs}

        unique: list[tuple[str, str]] = []
        seen: set[tuple[str, str]] = set()
        for mold_no, part_no in pairs:
            key = (mold_no.strip(), part_no.strip())
            if key not in seen:
                seen.add(key)
                unique.append(key)

        sem = asyncio.Semaphore(max(1, concurrency))
        out: dict[tuple[str, str], Optional[dict]] = {}

        async def _fetch_one(mold_no: str, part_no: str):
            async with sem:
                try:
                    cost = await ExternalCostService.fetch_cost_row(mold_no, part_no)
                except Exception as e:
                    logger.warning('[成本库] 查询失败 %s/%s: %s', mold_no, part_no, e)
                    cost = None
                return (mold_no, part_no), cost

        results = await asyncio.gather(*[_fetch_one(m, p) for m, p in unique])
        for key, cost in results:
            out[key] = cost
        return out

    @staticmethod
    async def project_exists(mold_no: str) -> bool:
        factory = get_cost_db_session_factory()
        if not factory:
            return False
        norm = normalize_mold_code(mold_no)
        prefix = norm
        async with factory() as session:
            r = await session.execute(
                text('SELECT 1 FROM project WHERE project_name ILIKE :p || \'%\' LIMIT 1'),
                {'p': prefix},
            )
            return r.first() is not None
