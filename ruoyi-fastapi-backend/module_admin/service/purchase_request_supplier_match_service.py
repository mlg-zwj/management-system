from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.dao.material_supplier_dao import MaterialSupplierDao
from module_admin.dao.partner_dao import PartnerDao
from module_admin.dao.purchase_request_detail_dao import PurchaseRequestDetailDao
from module_admin.dao.purchase_request_supplier_candidate_dao import PurchaseRequestSupplierCandidateDao
from module_admin.entity.do.partner_do import Partner
from module_admin.entity.vo.purchase_request_supplier_candidate_vo import (
    PurchaseRequestSupplierBatchMatchResultModel,
    PurchaseRequestSupplierCandidateModel,
    PurchaseRequestSupplierMatchResultModel,
)


class PurchaseRequestSupplierMatchService:
    RULE_VERSION = 'stage3_v1'

    @staticmethod
    def _clean_text(value: str | None) -> str:
        return str(value or '').strip()

    @classmethod
    async def _get_active_supplier(cls, db: AsyncSession, supplier_id: int) -> Partner | None:
        supplier = await PartnerDao.get_partner_by_id(db, supplier_id)
        if not supplier:
            return None
        if int(getattr(supplier, 'is_deleted', 0) or 0) == 1:
            return None
        if getattr(supplier, 'status', None) != 'active':
            return None
        if int(getattr(supplier, 'partner_type', 0) or 0) != 2:
            return None
        return supplier

    @classmethod
    async def _build_candidate_map(cls, db: AsyncSession, detail) -> dict[int, dict]:
        candidate_map: dict[int, dict] = {}
        material_category = cls._clean_text(getattr(detail, 'material_category', None)).lower() or None
        material_id = int(detail.material_id) if getattr(detail, 'material_id', None) is not None else None
        request_id = int(detail.request_id) if getattr(detail, 'request_id', None) is not None else None

        def append_candidate(
            supplier_id: int,
            supplier_name: str | None,
            *,
            source_type: str,
            score: float,
            reason: str,
        ) -> None:
            current = candidate_map.get(supplier_id)
            if not current:
                current = {
                    'request_id': request_id,
                    'request_detail_id': int(detail.id),
                    'material_id': material_id,
                    'material_category': material_category,
                    'partner_id': supplier_id,
                    'partner_name': supplier_name,
                    'match_score': 0.0,
                    'rank_score': 0.0,
                    'total_score': 0.0,
                    'match_reason_list': [],
                    'source_type_list': [],
                    'is_final': 0,
                    'rule_version': cls.RULE_VERSION,
                }
                candidate_map[supplier_id] = current
            current['partner_name'] = current.get('partner_name') or supplier_name
            current['match_score'] = round(float(current.get('match_score') or 0) + score, 2)
            current['total_score'] = round(float(current.get('match_score') or 0) + float(current.get('rank_score') or 0), 2)
            if reason and reason not in current['match_reason_list']:
                current['match_reason_list'].append(reason)
            if source_type and source_type not in current['source_type_list']:
                current['source_type_list'].append(source_type)

        if getattr(detail, 'supplier_id', None) is not None:
            supplier_id = int(detail.supplier_id)
            supplier = await cls._get_active_supplier(db, supplier_id)
            if supplier:
                append_candidate(
                    supplier_id,
                    getattr(supplier, 'partner_name', None),
                    source_type='existing_detail',
                    score=120,
                    reason='申请明细已指定供应商',
                )

        if material_id is not None:
            relations = await MaterialSupplierDao.get_active_by_material_id(db, material_id)
            for relation in relations:
                supplier_id = int(relation.supplier_id)
                supplier = await cls._get_active_supplier(db, supplier_id)
                if not supplier:
                    continue
                score = 80.0
                reason_list = ['物料已维护供应商关系']
                if int(getattr(relation, 'is_default', 0) or 0) == 1:
                    score += 20
                    reason_list.append('默认供应商')
                priority = int(getattr(relation, 'priority', 100) or 100)
                score += max(0, 20 - min(priority, 100) / 5)
                append_candidate(
                    supplier_id,
                    getattr(supplier, 'partner_name', None),
                    source_type='material_supplier',
                    score=score,
                    reason='；'.join(reason_list),
                )

        rules = await PurchaseRequestSupplierCandidateDao.list_rules(db, material_category, material_id)
        for rule in rules:
            supplier_id = int(rule.supplier_id)
            supplier = await cls._get_active_supplier(db, supplier_id)
            if not supplier:
                continue
            score = 60.0
            reason_list = ['命中供应商匹配规则']
            if material_category and cls._clean_text(getattr(rule, 'material_category', None)).lower() == material_category:
                score += 10
                reason_list.append('物料分类匹配')
            if material_id is not None and getattr(rule, 'material_id', None) is not None and int(rule.material_id) == material_id:
                score += 20
                reason_list.append('物料精确匹配')
            priority = int(getattr(rule, 'priority', 100) or 100)
            score += max(0, 10 - min(priority, 100) / 10)
            append_candidate(
                supplier_id,
                getattr(supplier, 'partner_name', None),
                source_type='match_rule',
                score=score,
                reason='；'.join(reason_list),
            )

        return candidate_map

    @classmethod
    async def match_request_detail_services(
        cls,
        db: AsyncSession,
        request_detail_id: int,
        operator_id: int | None = None,
    ) -> PurchaseRequestSupplierMatchResultModel:
        await PurchaseRequestSupplierCandidateDao.ensure_schema(db)
        detail = await PurchaseRequestDetailDao.get_purchase_request_detail_by_id(db, request_detail_id)
        if not detail:
            raise ValueError('Purchase request detail does not exist')

        candidate_map = await cls._build_candidate_map(db, detail)
        await PurchaseRequestSupplierCandidateDao.delete_candidates_by_detail_id(db, request_detail_id)

        sorted_candidates = sorted(
            candidate_map.values(),
            key=lambda item: (
                -float(item.get('total_score') or 0),
                str(item.get('partner_name') or ''),
                int(item.get('partner_id') or 0),
            ),
        )
        for index, candidate in enumerate(sorted_candidates, start=1):
            await PurchaseRequestSupplierCandidateDao.add_candidate(
                db,
                {
                    'request_id': candidate.get('request_id'),
                    'request_detail_id': candidate.get('request_detail_id'),
                    'material_id': candidate.get('material_id'),
                    'material_category': candidate.get('material_category'),
                    'partner_id': candidate.get('partner_id'),
                    'partner_name': candidate.get('partner_name'),
                    'match_score': candidate.get('match_score'),
                    'rank_score': candidate.get('rank_score'),
                    'total_score': candidate.get('total_score'),
                    'match_reason': '；'.join(candidate.get('match_reason_list') or []),
                    'source_type': ','.join(candidate.get('source_type_list') or []),
                    'rank_no': index,
                    'is_final': 0,
                    'rule_version': cls.RULE_VERSION,
                    'created_by': operator_id,
                    'created_at': datetime.now(),
                    'updated_at': datetime.now(),
                },
            )

        await db.commit()
        return PurchaseRequestSupplierMatchResultModel(
            request_id=int(detail.request_id) if getattr(detail, 'request_id', None) is not None else None,
            request_detail_id=request_detail_id,
            matched_count=len(sorted_candidates),
            message='Matched supplier candidates successfully' if sorted_candidates else 'No supplier candidates matched',
        )

    @classmethod
    async def match_request_services(
        cls,
        db: AsyncSession,
        request_id: int,
        operator_id: int | None = None,
    ) -> PurchaseRequestSupplierBatchMatchResultModel:
        await PurchaseRequestSupplierCandidateDao.ensure_schema(db)
        detail_list = await PurchaseRequestDetailDao.get_purchase_request_detail_list_by_request_id(db, request_id)
        results: list[PurchaseRequestSupplierMatchResultModel] = []
        matched_detail_count = 0
        total_candidate_count = 0
        for detail in detail_list:
            if getattr(detail, 'id', None) is None:
                continue
            result = await cls.match_request_detail_services(db, int(detail.id), operator_id=operator_id)
            results.append(result)
            if result.matched_count > 0:
                matched_detail_count += 1
            total_candidate_count += int(result.matched_count or 0)
        return PurchaseRequestSupplierBatchMatchResultModel(
            request_id=request_id,
            detail_count=len([detail for detail in detail_list if getattr(detail, 'id', None) is not None]),
            matched_detail_count=matched_detail_count,
            total_candidate_count=total_candidate_count,
            results=results,
        )

    @classmethod
    async def list_candidates_by_detail_services(
        cls,
        db: AsyncSession,
        request_detail_id: int,
    ) -> list[PurchaseRequestSupplierCandidateModel]:
        rows = await PurchaseRequestSupplierCandidateDao.list_candidates_by_detail_id(db, request_detail_id)
        return [PurchaseRequestSupplierCandidateModel.model_validate(row) for row in rows]
