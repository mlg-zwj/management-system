from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from exceptions.exception import ServiceException
from module_admin.dao.material_dao import MaterialDao
from module_admin.dao.material_supplier_dao import MaterialSupplierDao


class MaterialCleanupService:
    @classmethod
    def _build_dirty_reason(cls, candidate: dict[str, Any]) -> str:
        reasons: list[str] = []
        if candidate.get('orphan_mold'):
            reasons.append('模具关联失效')
        if candidate.get('orphan_part'):
            reasons.append('零件关联失效')
        return '、'.join(reasons) or '疑似脏数据'

    @classmethod
    def _resolve_recommended_action(cls, summary: dict[str, int]) -> str:
        if int(summary.get('total_usage_count', 0) or 0) > 0:
            return 'blocked'
        soft_relation_total = (
            int(summary.get('bom_count', 0) or 0)
            + int(summary.get('material_requirement_count', 0) or 0)
            + int(summary.get('material_supplier_count', 0) or 0)
        )
        if soft_relation_total > 0:
            return 'manual_review'
        return 'hard_delete'

    @classmethod
    async def scan_orphan_materials(cls, db: AsyncSession) -> list[dict[str, Any]]:
        candidates = await MaterialDao.scan_orphan_candidates(db)
        candidate_ids = [int(item['id']) for item in candidates if item.get('id') is not None]
        relation_summary = await MaterialDao.get_cleanup_relation_summary(db, candidate_ids)
        rows: list[dict[str, Any]] = []
        for candidate in candidates:
            material_id = int(candidate['id'])
            summary = relation_summary.get(material_id, {})
            rows.append(
                {
                    'material_id': material_id,
                    'material_no': candidate.get('material_no'),
                    'material_name': candidate.get('material_name'),
                    'mold_id': candidate.get('mold_id'),
                    'part_id': candidate.get('part_id'),
                    'dirty_reason': cls._build_dirty_reason(candidate),
                    'usage_summary': summary,
                    'recommended_action': cls._resolve_recommended_action(summary),
                }
            )
        return rows

    @classmethod
    async def build_cleanup_preview(cls, db: AsyncSession, material_ids: list[int] | None = None) -> dict[str, Any]:
        rows = await cls.scan_orphan_materials(db)
        normalized_ids = {int(item) for item in (material_ids or []) if item is not None}
        if normalized_ids:
            rows = [row for row in rows if int(row['material_id']) in normalized_ids]
        return {
            'rows': rows,
            'total_count': len(rows),
            'hard_delete_count': sum(1 for row in rows if row.get('recommended_action') == 'hard_delete'),
            'manual_review_count': sum(1 for row in rows if row.get('recommended_action') == 'manual_review'),
            'blocked_count': sum(1 for row in rows if row.get('recommended_action') == 'blocked'),
        }

    @classmethod
    async def hard_delete_dirty_materials(
        cls, db: AsyncSession, material_ids: list[int], operator_id: int | None = None
    ) -> dict[str, Any]:
        normalized_ids = sorted({int(item) for item in material_ids if item is not None})
        if not normalized_ids:
            raise ServiceException(message='请选择需要清理的物料')
        preview = await cls.build_cleanup_preview(db, normalized_ids)
        preview_rows = preview.get('rows', [])
        found_ids = {int(row['material_id']) for row in preview_rows}
        missing_ids = [material_id for material_id in normalized_ids if material_id not in found_ids]
        if missing_ids:
            raise ServiceException(message=f'以下物料不在可清理候选集中: {",".join(map(str, missing_ids))}')

        blocked_rows = [row for row in preview_rows if row.get('recommended_action') != 'hard_delete']
        if blocked_rows:
            blocked_labels = [str(row.get('material_no') or row.get('material_id')) for row in blocked_rows]
            raise ServiceException(message=f'以下物料当前不允许硬删除: {",".join(blocked_labels)}')

        await MaterialSupplierDao.hard_delete_by_material_ids(db, normalized_ids)
        await MaterialDao.hard_delete(db, normalized_ids)
        await db.commit()
        return {
            'deleted_count': len(normalized_ids),
            'material_ids': normalized_ids,
            'operator_id': operator_id,
        }
