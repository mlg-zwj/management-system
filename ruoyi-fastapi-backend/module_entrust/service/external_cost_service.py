"""成本核算库（mold_cost_db）只读查询"""
import asyncio
import logging
from decimal import Decimal
from typing import Any, Optional

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from config.external_db import get_cost_db_session_factory
from module_entrust.service.drawing_service import normalize_mold_code

logger = logging.getLogger(__name__)

_COST_ROW_SQL = text(r"""
    SELECT
        s.part_code,
        s.part_name,
        f.material,
        f.quantity,
        f.length_mm,
        f.width_mm,
        f.thickness_mm,
        COALESCE(f.calculated_weight_kg, s.weight_kg) AS weight_kg,
        f.heat_treatment,
        s.heat_treatment_unit_price,
        s.heat_treatment_cost,
        s.processing_cost_total,
        s.process_description,
        s.material_unit_price,
        s.total_cost AS single_total_cost,
        s.total_cost,
        COALESCE(s.updated_at, j.updated_at) AS sheet_updated_at,
        regexp_replace(
            regexp_replace(COALESCE(j.prt_file_name, j.dwg_file_name, :mold_token), '\.(dwg|prt)$', '', 'i'),
            '-\d{8}$',
            ''
        ) AS project_name
    FROM public.jobs j
    JOIN public.subgraphs s ON s.job_id = j.job_id
    LEFT JOIN LATERAL (
        SELECT
            ft.material,
            ft.heat_treatment,
            ft.quantity,
            ft.length_mm,
            ft.width_mm,
            ft.thickness_mm,
            ft.calculated_weight_kg
        FROM public.features ft
        WHERE ft.subgraph_id = s.subgraph_id
          AND (ft.job_id = j.job_id OR ft.job_id IS NULL)
        ORDER BY
            CASE WHEN ft.job_id = j.job_id THEN 0 ELSE 1 END,
            COALESCE(ft.version, 0) DESC,
            COALESCE(ft.created_at, TIMESTAMP 'epoch') DESC,
            ft.feature_id DESC
        LIMIT 1
    ) f ON TRUE
    WHERE UPPER(TRIM(s.part_code)) = UPPER(TRIM(:part_no))
      AND (
        COALESCE(j.dwg_file_name, '') ILIKE '%' || :mold_token || '%'
        OR COALESCE(j.prt_file_name, '') ILIKE '%' || :mold_token || '%'
        OR COALESCE(j.dwg_file_name, '') ILIKE '%' || :mold_dot_token || '%'
        OR COALESCE(j.prt_file_name, '') ILIKE '%' || :mold_dot_token || '%'
      )
    ORDER BY
        CASE WHEN j.completed_at IS NOT NULL THEN 0 ELSE 1 END,
        COALESCE(j.updated_at, j.created_at) DESC NULLS LAST,
        COALESCE(s.updated_at, s.created_at) DESC NULLS LAST
    LIMIT 1
""")

_PROJECT_EXISTS_SQL = text("""
    SELECT 1
    FROM public.jobs j
    WHERE COALESCE(j.dwg_file_name, '') ILIKE '%' || :mold_token || '%'
       OR COALESCE(j.prt_file_name, '') ILIKE '%' || :mold_token || '%'
       OR COALESCE(j.dwg_file_name, '') ILIKE '%' || :mold_dot_token || '%'
       OR COALESCE(j.prt_file_name, '') ILIKE '%' || :mold_dot_token || '%'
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
        """按模号+零件号从成本库取最新核算行；模号需能在 job 文件名中匹配。"""
        factory = get_cost_db_session_factory()
        if not factory:
            logger.warning('[成本库] 未配置 COST_DB 连接')
            return None

        norm = normalize_mold_code(mold_no)
        mold_token = norm.replace('.', '-')
        mold_dot_token = norm.replace('-', '.')

        try:
            async with factory() as session:
                row = (
                    await session.execute(
                        _COST_ROW_SQL,
                        {
                            'part_no': part_no.strip(),
                            'mold_token': mold_token,
                            'mold_dot_token': mold_dot_token,
                        },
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
        mold_token = norm.replace('.', '-')
        mold_dot_token = norm.replace('-', '.')
        async with factory() as session:
            r = await session.execute(
                _PROJECT_EXISTS_SQL,
                {'mold_token': mold_token, 'mold_dot_token': mold_dot_token},
            )
            return r.first() is not None
