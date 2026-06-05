"""从 entrust_upload_lines 按项目+模具+零件查询排产字段"""
from __future__ import annotations

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from module_entrust.entity.do.entrust_do import EntrustUploadBatch, EntrustUploadLine


def _norm_part(part_no: str | None) -> str:
    return (part_no or '').strip().upper()


def _norm_mold(mold_code: str | None) -> str:
    return (mold_code or '').strip().upper()


async def lookup_upload_line_flags(
    db: AsyncSession,
    *,
    project_id: int | None,
    mold_code: str | None,
    part_no: str | None,
) -> dict:
    """返回 is_first_operation / is_end_operation（未找到则为 None）"""
    if not project_id:
        return {'is_first_operation': None, 'is_end_operation': None}

    mold_norm = _norm_mold(mold_code)
    part_norm = _norm_part(part_no)
    if not part_norm:
        return {'is_first_operation': None, 'is_end_operation': None}

    mold_cond = or_(
        func.upper(func.trim(EntrustUploadLine.mold_code_norm)) == mold_norm,
        func.upper(func.trim(EntrustUploadLine.mold_no)) == mold_norm,
    ) if mold_norm else True

    line = (await db.execute(
        select(EntrustUploadLine)
        .join(EntrustUploadBatch, EntrustUploadLine.batch_id == EntrustUploadBatch.id)
        .where(
            EntrustUploadBatch.project_id == project_id,
            func.upper(func.trim(EntrustUploadLine.part_no)) == part_norm,
            mold_cond,
        )
        .order_by(EntrustUploadLine.id.desc())
        .limit(1)
    )).scalar_one_or_none()

    if not line:
        return {'is_first_operation': None, 'is_end_operation': None}
    return {
        'is_first_operation': line.is_first_operation,
        'is_end_operation': line.is_end_operation,
    }


async def build_end_operation_map(
    db: AsyncSession,
    *,
    project_id: int | None,
    parts: list[tuple[str | None, str | None]],
) -> dict[tuple[str, str], bool | None]:
    """批量查询 (mold, part) -> is_end_operation"""
    result: dict[tuple[str, str], bool | None] = {}
    for mold_code, part_no in parts:
        key = (_norm_mold(mold_code), _norm_part(part_no))
        if not key[1] or key in result:
            continue
        flags = await lookup_upload_line_flags(
            db, project_id=project_id, mold_code=mold_code, part_no=part_no,
        )
        result[key] = flags.get('is_end_operation')
    return result
