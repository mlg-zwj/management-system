from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any

import psycopg2
from psycopg2.extras import RealDictCursor

from config.env import ExternalHoursDbConfig
from utils.log_util import logger

EXTERNAL_HOURS_QUERY_TIMEOUT_MS = 8000


@dataclass
class ExternalHoursLookupResult:
    mold_no: str | None = None
    part_no: str | None = None
    job_id: str | None = None
    subgraph_id: str | None = None
    part_name: str | None = None
    weight_kg: Decimal | None = None
    calculated_weight_kg: Decimal | None = None
    material: str | None = None
    heat_treatment: str | None = None
    quantity: int | None = None
    length_mm: Decimal | None = None
    width_mm: Decimal | None = None
    thickness_mm: Decimal | None = None
    process_description: str | None = None
    dwg_file_name: str | None = None
    prt_file_name: str | None = None
    hours_by_operation: dict[str, Decimal] = field(default_factory=dict)
    message: str | None = None


class ExternalHoursLookupService:
    OPERATION_FIELD_MAP: dict[str, tuple[str, ...]] = {
        '大水磨': ('large_grinding_time',),
        '小磨床': ('small_grinding_time',),
        '中丝': ('wire_time',),
        '快丝': ('wire_time',),
        '慢丝': ('wire_time',),
        '线割': ('wire_time',),
        '电火花': ('edm_time',),
        '放电': ('edm_time',),
        '放电加工': ('edm_time',),
        '雕刻': ('engraving_time',),
        '铣床': ('milling_machine_time',),
        '钻铣床': ('milling_machine_time',),
    }
    FIELD_LOG_LABEL_MAP: dict[str, str] = {
        'large_grinding_time': '大水磨',
        'small_grinding_time': '小磨床',
        'wire_time': '线割',
        'edm_time': '电火花',
        'engraving_time': '雕刻',
        'drilling_time': 'CNC钻孔',
        'milling_machine_time': '铣床',
    }

    @classmethod
    async def get_part_operation_hours(
        cls,
        mold_no: str | None,
        part_no: str | None,
    ) -> ExternalHoursLookupResult:
        return await asyncio.to_thread(cls._get_part_operation_hours_sync, mold_no, part_no)

    @classmethod
    def _get_part_operation_hours_sync(
        cls,
        mold_no: str | None,
        part_no: str | None,
    ) -> ExternalHoursLookupResult:
        result = ExternalHoursLookupResult(mold_no=cls._clean(mold_no), part_no=cls._clean(part_no))
        if not result.mold_no or not result.part_no:
            result.message = 'missing_mold_or_part'
            return result

        pattern_values = [f'%{candidate}%' for candidate in cls._build_mold_candidates(result.mold_no)]
        if not pattern_values:
            result.message = 'missing_mold_pattern'
            return result

        query = cls._build_query(len(pattern_values))
        params: list[Any] = [result.part_no]
        for pattern in pattern_values:
            params.extend([pattern, pattern])

        try:
            with psycopg2.connect(
                host=ExternalHoursDbConfig.remote_pg_host,
                port=ExternalHoursDbConfig.remote_pg_port,
                dbname=ExternalHoursDbConfig.remote_pg_db,
                user=ExternalHoursDbConfig.remote_pg_user,
                password=ExternalHoursDbConfig.remote_pg_password,
                connect_timeout=5,
                options=f'-c statement_timeout={EXTERNAL_HOURS_QUERY_TIMEOUT_MS}',
            ) as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cursor:
                    cursor.execute(query, params)
                    row = cursor.fetchone()
        except Exception as exc:
            logger.warning(f'查询外部工时库失败 mold_no={result.mold_no} part_no={result.part_no}: {exc}')
            result.message = f'lookup_failed:{exc}'
            return result

        if not row:
            result.message = 'not_found'
            logger.warning(f'外部工时未匹配到记录 mold_no={result.mold_no} part_no={result.part_no}')
            return result

        result.job_id = row.get('job_id')
        result.subgraph_id = row.get('subgraph_id')
        result.part_name = cls._clean(row.get('part_name'))
        result.weight_kg = cls._parse_decimal(row.get('weight_kg'))
        result.calculated_weight_kg = cls._parse_decimal(row.get('calculated_weight_kg'))
        result.material = cls._clean(row.get('material'))
        result.heat_treatment = cls._clean(row.get('heat_treatment'))
        result.quantity = cls._parse_int(row.get('quantity'))
        result.length_mm = cls._parse_decimal(row.get('length_mm'))
        result.width_mm = cls._parse_decimal(row.get('width_mm'))
        result.thickness_mm = cls._parse_decimal(row.get('thickness_mm'))
        result.process_description = row.get('process_description')
        result.dwg_file_name = row.get('dwg_file_name')
        result.prt_file_name = row.get('prt_file_name')
        result.hours_by_operation = cls._extract_hours_by_operation(row)
        result.message = 'matched'
        logger.info(
            '外部工时匹配成功 mold_no={} part_no={} job_id={} subgraph_id={} part_name={} weight_kg={} '
            'calculated_weight_kg={} material={} heat_treatment={} quantity={} length_mm={} width_mm={} '
            'thickness_mm={} process_description={} dwg_file_name={} prt_file_name={} hours_by_operation={}',
            result.mold_no,
            result.part_no,
            result.job_id,
            result.subgraph_id,
            result.part_name,
            result.weight_kg,
            result.calculated_weight_kg,
            result.material,
            result.heat_treatment,
            result.quantity,
            result.length_mm,
            result.width_mm,
            result.thickness_mm,
            result.process_description,
            result.dwg_file_name,
            result.prt_file_name,
            cls._format_hours_by_operation_for_log(result.hours_by_operation),
        )
        zero_or_missing_fields = cls._collect_zero_or_missing_fields(row)
        if zero_or_missing_fields:
            logger.warning(
                '外部工时存在空值或零值 mold_no={} part_no={} job_id={} subgraph_id={} zero_or_missing={}',
                result.mold_no,
                result.part_no,
                result.job_id,
                result.subgraph_id,
                zero_or_missing_fields,
            )
        return result

    @classmethod
    def _build_query(cls, pattern_count: int) -> str:
        pattern_clause = ' OR '.join(
            '(COALESCE(j.dwg_file_name, \'\') ILIKE %s OR COALESCE(j.prt_file_name, \'\') ILIKE %s)'
            for _ in range(pattern_count)
        )
        return f"""
SELECT
    j.job_id::text AS job_id,
    j.dwg_file_name,
    j.prt_file_name,
    j.updated_at AS job_updated_at,
    j.created_at AS job_created_at,
    j.completed_at,
    s.subgraph_id,
    s.part_code,
    s.part_name,
    s.weight_kg,
    f.material,
    f.heat_treatment,
    f.quantity,
    f.length_mm,
    f.width_mm,
    f.thickness_mm,
    f.calculated_weight_kg,
    s.process_description,
    s.large_grinding_time,
    s.small_grinding_time,
    s.edm_time,
    s.engraving_time,
    s.wire_time,
    s.drilling_time,
    s.milling_machine_time,
    s.updated_at AS subgraph_updated_at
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
WHERE s.part_code = %s
  AND ({pattern_clause})
ORDER BY
    CASE WHEN COALESCE(j.prt_file_name, '') <> '' THEN 0 ELSE 1 END,
    CASE WHEN j.completed_at IS NOT NULL THEN 0 ELSE 1 END,
    COALESCE(j.updated_at, j.created_at) DESC,
    COALESCE(s.updated_at, s.created_at) DESC
LIMIT 1
"""

    @classmethod
    def _extract_hours_by_operation(cls, row: dict[str, Any]) -> dict[str, Decimal]:
        hours_by_operation: dict[str, Decimal] = {}
        for operation_name, field_names in cls.OPERATION_FIELD_MAP.items():
            value = None
            for field_name in field_names:
                value = cls._parse_decimal(row.get(field_name))
                if value is not None:
                    break
            if value is not None:
                hours_by_operation[operation_name] = value
        return hours_by_operation

    @classmethod
    def _build_mold_candidates(cls, mold_no: str | None) -> list[str]:
        normalized = cls._clean(mold_no)
        if not normalized:
            return []
        candidates: list[str] = []
        for item in [normalized, normalized.replace('-', '.'), normalized.replace('.', '-')]:
            if item and item not in candidates:
                candidates.append(item)
        return candidates

    @staticmethod
    def _clean(value: Any) -> str | None:
        text = str(value or '').strip()
        return text or None

    @staticmethod
    def _parse_decimal(value: Any) -> Decimal | None:
        if value is None:
            return None
        if isinstance(value, Decimal):
            return value
        try:
            return Decimal(str(value).strip())
        except Exception:
            return None

    @staticmethod
    def _parse_int(value: Any) -> int | None:
        if value is None:
            return None
        try:
            return int(Decimal(str(value).strip()))
        except Exception:
            return None

    @classmethod
    def is_external_operation(cls, operation_name: str | None) -> bool:
        return bool(operation_name) and operation_name in cls.OPERATION_FIELD_MAP

    @classmethod
    def _collect_zero_or_missing_fields(cls, row: dict[str, Any]) -> list[str]:
        zero_or_missing_fields: list[str] = []
        for field_name, label in cls.FIELD_LOG_LABEL_MAP.items():
            value = cls._parse_decimal(row.get(field_name))
            if value is None or value <= 0:
                rendered = 'NULL' if value is None else str(value)
                zero_or_missing_fields.append(f'{label}={rendered}')
        return zero_or_missing_fields

    @staticmethod
    def _format_hours_by_operation_for_log(hours_by_operation: dict[str, Decimal]) -> dict[str, str]:
        return {operation_name: str(hours) for operation_name, hours in hours_by_operation.items()}
