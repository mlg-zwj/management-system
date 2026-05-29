"""委外清单库（178 outsource_order）只读查询"""
import logging
from typing import Optional

from sqlalchemy import text

from config.external_db import get_outsource_db_session_factory
from module_entrust.service.drawing_service import normalize_mold_code

logger = logging.getLogger(__name__)

_OUTSOURCE_ROW_SQL = text("""
    SELECT
        mold_no, part_no, part_name, outsource_scope,
        theoretical_weight, heat_treatment,
        accounting_unit_price, accounting_heat_treatment_fee,
        accounting_processing_fee, accounting_process,
        quantity, material, length, width, height
    FROM outsource_order
    WHERE (is_deleted IS NULL OR is_deleted = 0)
      AND UPPER(TRIM(part_no)) = UPPER(TRIM(:part_no))
      AND (
        UPPER(TRIM(mold_no)) = UPPER(TRIM(:mold_raw))
        OR UPPER(TRIM(mold_no)) = UPPER(TRIM(:mold_norm))
        OR UPPER(TRIM(mold_no)) = UPPER(REPLACE(TRIM(:mold_raw), '.', '-'))
      )
    ORDER BY updated_at DESC NULLS LAST
    LIMIT 1
""")


class ExternalOutsourceService:
    @staticmethod
    async def fetch_outsource_row(mold_no: str, part_no: str) -> Optional[dict]:
        factory = get_outsource_db_session_factory()
        if not factory:
            logger.warning('[委外清单] 未配置 OUTSOURCE_DB 连接')
            return None

        norm = normalize_mold_code(mold_no)
        async with factory() as session:
            row = (
                await session.execute(
                    _OUTSOURCE_ROW_SQL,
                    {'mold_raw': mold_no.strip(), 'mold_norm': norm, 'part_no': part_no.strip()},
                )
            ).mappings().first()

        if not row:
            return None
        return dict(row)

    @staticmethod
    async def is_in_outsource_list(mold_no: str, part_no: str) -> bool:
        row = await ExternalOutsourceService.fetch_outsource_row(mold_no, part_no)
        return row is not None
